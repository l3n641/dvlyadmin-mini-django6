# -*- coding: utf-8 -*-

"""
@Remark: 标准产品母档案关联仓库商品搜索服务类
"""
from __future__ import annotations

from django.db.models import Q, Sum

from apps.base_service import BaseService
from apps.goods.models import Goods
from apps.stock.models import StockList


class ProfileService(BaseService):
    """标准产品母档案业务服务"""

    def search_warehouse_goods(
        self,
        *,
        search_field: str = "all",
        keyword: str = "",
        page: int = 1,
        limit: int = 20,
    ) -> dict:
        """
        按 SKU (goods_code) / SPU (spu) / 标题 (goods_desc) 搜索仓库 goods 表产品，
        返回商品基础信息、全部图片与实时可售库存。
        """
        sf = str(search_field or "all").strip().lower()
        kw = str(keyword or "").strip()
        page_num = max(1, int(page or 1))
        page_limit = min(100, max(1, int(limit or 20)))

        qs = Goods.objects.filter(is_delete=False).order_by("-create_datetime")
        if kw:
            if sf == "sku":
                qs = qs.filter(Q(goods_code__icontains=kw) | Q(goods_barcode__icontains=kw))
            elif sf == "spu":
                qs = qs.filter(spu__icontains=kw)
            elif sf == "title":
                qs = qs.filter(goods_desc__icontains=kw)
            else:
                qs = qs.filter(
                    Q(goods_code__icontains=kw)
                    | Q(spu__icontains=kw)
                    | Q(goods_desc__icontains=kw)
                    | Q(goods_barcode__icontains=kw)
                )

        total = qs.count()
        offset = (page_num - 1) * page_limit
        goods_list = list(qs[offset : offset + page_limit])

        codes = [g.goods_code for g in goods_list if g.goods_code]
        stock_map: dict[str, int] = {}
        if codes:
            stock_rows = (
                StockList.objects.filter(goods_code__in=codes, is_delete=False)
                .values("goods_code")
                .annotate(
                    can_order=Sum("can_order_stock"),
                    on_hand=Sum("on_hand_stock"),
                )
            )
            for row in stock_rows:
                can_order = int(row.get("can_order") or 0)
                on_hand = int(row.get("on_hand") or 0)
                stock_map[row["goods_code"]] = max(0, can_order if can_order > 0 else on_hand)

        items = []
        for g in goods_list:
            collected_images = []
            if g.goods_image and str(g.goods_image).strip():
                collected_images.append(str(g.goods_image).strip())
            if isinstance(g.goods_images, list):
                for img in g.goods_images:
                    u = str(img or "").strip()
                    if u and u not in collected_images:
                        collected_images.append(u)

            items.append(
                {
                    "id": str(g.id),
                    "goods_code": g.goods_code,
                    "spu": g.spu or "",
                    "goods_desc": g.goods_desc or "",
                    "goods_brand": g.goods_brand or "",
                    "goods_barcode": g.goods_barcode or "",
                    "goods_weight": int(round(float(g.goods_weight or 0))),
                    "goods_w": float(g.goods_w or 0),
                    "goods_d": float(g.goods_d or 0),
                    "goods_h": float(g.goods_h or 0),
                    "goods_cost": float(g.goods_cost or 0),
                    "goods_price": float(g.goods_price or 0),
                    "goods_image": collected_images[0] if collected_images else "",
                    "goods_images": collected_images,
                    "available_stock": stock_map.get(g.goods_code, 0),
                }
            )

        return {
            "items": items,
            "page": page_num,
            "limit": page_limit,
            "total": total,
        }
