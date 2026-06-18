# Pixel Avatar — 像素头像生成器

一个生成配对头像 SVG 的小型 Python 工具：

- `*-static.svg`：透明背景的静态 5×5 像素头像
- `*-dynamic.svg`：相同头像，每隔 0.3 秒反转一行，产生动画效果

基础图像始终是左右对称的 5×5 方格网格。填充格子使用统一的颜色，透明格子留空，基础网格填充 5~13 个格子。

## 用法

随机生成头像：

```bash
python3 avatar_generator.py --output-dir avatars --name agent --size 256
```

确定性输出（可复现）：

```bash
python3 avatar_generator.py --output-dir avatars --name agent --seed demo --color '#4f8cff'
```

### 选项

| 参数 | 说明 |
|------|------|
| `-o, --output-dir` | 输出 SVG 文件的目录（默认 `avatars/`）|
| `-n, --name` | 输出文件的基础名称（默认 `avatar`）|
| `-s, --size` | SVG 的宽高像素值，范围 5~256（默认 256）|
| `--seed` | 可选的随机种子，用于确定性生成 |
| `--color` | 可选的单一填充色，格式为 `#RRGGBB` |
| `--min-filled` | 最小填充格子数（默认 5）|
| `--max-filled` | 最大填充格子数（默认 13）|

## 动画说明

动态 SVG 动画循环周期为 1.5 秒：

| 时间段 | 反转的行 |
|--------|----------|
| 0.0s — 0.3s | 第 1 行 |
| 0.3s — 0.6s | 第 2 行 |
| 0.6s — 0.9s | 第 3 行 |
| 0.9s — 1.2s | 第 4 行 |
| 1.2s — 1.5s | 第 5 行 |

例如，原始行 `01010` 在该行的动画时段中显示为 `10101`。

## 测试

```bash
python3 -m unittest
```

## 示例

![动态动画](./examples/sample-dynamic.svg)

![静态头像](./examples/sample-static.svg)

## 许可

MIT
