import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

// 源目录 (Vite 默认输出目录)
const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const distPath = path.resolve(__dirname, '../../dist');

// 目标目录列表
const targetDirs: string[] = [
    path.resolve(__dirname, '../../../backend/frontend/lyadmin'),
];

console.log('开始复制构建文件到backend...');
console.log(`源目录: ${distPath}`);

// 复制到所有目标目录
targetDirs.forEach((target: string) => {
    try {
        fs.mkdirSync(target, { recursive: true }); // 确保目录存在
        fs.rmSync(target, { recursive: true, force: true }); // 清空目录
        fs.mkdirSync(target, { recursive: true });
        fs.cpSync(distPath, target, { recursive: true });
        console.log(`✓ 成功复制到: ${target}`);
    } catch (err: unknown) {
        const message = err instanceof Error ? err.message : String(err);
        console.error(`✗ 复制到 ${target} 失败:`, message);
    }
});

console.log('打包复制操作完成');
