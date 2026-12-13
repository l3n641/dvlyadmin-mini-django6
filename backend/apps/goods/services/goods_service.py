# -*- coding: utf-8 -*-

"""
@Remark: 商品、商品基础属性、供应商、图册及下拉选项业务服务类
"""
from __future__ import annotations

import datetime
import os

from django.conf import settings
from django.db import transaction

from apps.base_service import BaseService, ServiceError
from apps.goods.models import (
    Goods,
    GoodsBrand,
    GoodsClass,
    GoodsColor,
    GoodsOrigin,
    GoodsShape,
    GoodsSpecs,
    GoodsUnit,
    Supplier,
)
from config import DOMAIN_HOST

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp"}


class GoodsService(BaseService):
    """商品主数据、基础属性、供应商、图册与下拉选项业务服务"""

    @transaction.atomic
    def soft_delete_goods(self, queryset) -> None:
        """逻辑删除商品"""
        queryset.update(is_delete=True, **self.update_audit_fields())

    @transaction.atomic
    def sync_attribute_rename(self, goods_field: str, old_val: str, new_val: str) -> None:
        """同步商品基础属性名称变更到关联商品"""
        if old_val and old_val != new_val:
            Goods.objects.filter(**{goods_field: old_val, "is_delete": False}).update(**{goods_field: new_val})

    @transaction.atomic
    def delete_attribute_items(self, queryset, *, attr_field: str, goods_field: str, label: str) -> None:
        """逻辑删除商品基础属性（校验未被商品使用）"""
        names = list(queryset.values_list(attr_field, flat=True))
        if Goods.objects.filter(**{f"{goods_field}__in": names, "is_delete": False}).exists():
            raise ServiceError(f"所选{label}已被商品使用，无法直接删除")
        queryset.update(is_delete=True, **self.update_audit_fields())

    @transaction.atomic
    def delete_goods_classes(self, queryset) -> None:
        """逻辑删除商品类别（校验无未删子类别且未被商品使用）"""
        ids = list(queryset.values_list("id", flat=True))
        if GoodsClass.objects.filter(parent_id__in=ids, is_delete=False).exclude(id__in=ids).exists():
            raise ServiceError("所选商品类别下存在子类别，请先删除子类别")
        names = list(queryset.values_list("goods_class", flat=True))
        if Goods.objects.filter(goods_class__in=names, is_delete=False).exists():
            raise ServiceError("所选商品类别已被商品使用，无法直接删除")
        queryset.update(is_delete=True, **self.update_audit_fields())

    @staticmethod
    def _extract_goods_suppliers(goods_obj: Goods) -> list[str]:
        suppliers = list(goods_obj.goods_suppliers or [])
        if not suppliers and goods_obj.goods_supplier:
            suppliers = [
                s.strip()
                for s in goods_obj.goods_supplier.replace("，", ",").split(",")
                if s.strip()
            ]
        return suppliers

    @transaction.atomic
    def sync_supplier_rename(self, old_val: str, new_val: str) -> None:
        """同步供应商名称变更到关联商品的供应商列表与冗余字符串"""
        if not old_val or old_val == new_val:
            return
        for goods_obj in Goods.objects.filter(is_delete=False, goods_supplier__icontains=old_val):
            suppliers = self._extract_goods_suppliers(goods_obj)
            if old_val in suppliers:
                updated_suppliers = [new_val if s == old_val else s for s in suppliers]
                goods_obj.goods_suppliers = updated_suppliers
                goods_obj.goods_supplier = ", ".join(updated_suppliers)
                goods_obj.save(update_fields=["goods_suppliers", "goods_supplier", "update_datetime"])

    @transaction.atomic
    def delete_suppliers(self, queryset) -> None:
        """逻辑删除供应商（校验未被商品使用）"""
        names = set(queryset.values_list("supplier_name", flat=True))
        for goods_obj in Goods.objects.filter(is_delete=False).only("goods_supplier", "goods_suppliers"):
            suppliers = self._extract_goods_suppliers(goods_obj)
            if any(name in names for name in suppliers):
                raise ServiceError("所选供应商已被商品使用，无法直接删除")
        queryset.update(is_delete=True, **self.update_audit_fields())

    def get_options(self) -> dict:
        """获取商品管理全部公共下拉选项"""
        return {
            "goods_unit_list": list(
                GoodsUnit.objects.filter(is_delete=False)
                .order_by("-create_datetime")
                .values("id", "goods_unit")
            ),
            "goods_class_list": list(
                GoodsClass.objects.filter(is_delete=False)
                .order_by("sort", "-create_datetime")
                .values("id", "goods_class", "parent", "sort")
            ),
            "goods_color_list": list(
                GoodsColor.objects.filter(is_delete=False)
                .order_by("-create_datetime")
                .values("id", "goods_color")
            ),
            "goods_brand_list": list(
                GoodsBrand.objects.filter(is_delete=False)
                .order_by("-create_datetime")
                .values("id", "goods_brand")
            ),
            "goods_shape_list": list(
                GoodsShape.objects.filter(is_delete=False)
                .order_by("-create_datetime")
                .values("id", "goods_shape")
            ),
            "goods_specs_list": list(
                GoodsSpecs.objects.filter(is_delete=False)
                .order_by("-create_datetime")
                .values("id", "goods_specs")
            ),
            "goods_origin_list": list(
                GoodsOrigin.objects.filter(is_delete=False)
                .order_by("-create_datetime")
                .values("id", "goods_origin")
            ),
            "supplier_list": list(
                Supplier.objects.filter(is_delete=False)
                .order_by("-create_datetime")
                .values("id", "supplier_name", "supplier_city", "supplier_level")
            ),
        }

    def list_gallery_images(self, keyword: str = "") -> list[dict]:
        """扫描本地媒体目录并合并商品引用的外部图片，按修改时间倒序返回图册列表"""
        kw = (keyword or "").strip().lower()
        domain = (DOMAIN_HOST or "").rstrip("/")
        media_url = settings.MEDIA_URL if settings.MEDIA_URL.startswith("/") else f"/{settings.MEDIA_URL}"
        if not media_url.endswith("/"):
            media_url += "/"

        items = []
        seen_urls = set()

        media_root = str(settings.MEDIA_ROOT)
        if os.path.isdir(media_root):
            disk_files = []
            for root, _dirs, files in os.walk(media_root):
                for fname in files:
                    ext = os.path.splitext(fname)[1].lower()
                    if ext not in IMAGE_EXTENSIONS:
                        continue
                    if kw and kw not in fname.lower():
                        continue
                    full_path = os.path.join(root, fname)
                    try:
                        mtime = os.path.getmtime(full_path)
                    except OSError:
                        mtime = 0
                    rel_path = os.path.relpath(full_path, media_root).replace(os.sep, "/")
                    disk_files.append((mtime, fname, rel_path))

            disk_files.sort(key=lambda x: x[0], reverse=True)
            for mtime, fname, rel_path in disk_files:
                url = f"{domain}{media_url}{rel_path}"
                if url not in seen_urls:
                    seen_urls.add(url)
                    update_time = (
                        datetime.datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M:%S")
                        if mtime
                        else ""
                    )
                    items.append({
                        "url": url,
                        "name": fname,
                        "update_time": update_time,
                    })

        for goods_obj in Goods.objects.filter(is_delete=False).only("goods_image", "goods_images"):
            urls = []
            if isinstance(goods_obj.goods_images, list):
                urls.extend(goods_obj.goods_images)
            if goods_obj.goods_image:
                urls.append(goods_obj.goods_image)
            for raw_url in urls:
                url = str(raw_url or "").strip()
                if not url or url in seen_urls:
                    continue
                fname = os.path.basename(url.split("?")[0]) or url
                if kw and kw not in fname.lower():
                    continue
                seen_urls.add(url)
                items.append({
                    "url": url,
                    "name": fname,
                    "update_time": "",
                })

        return items
