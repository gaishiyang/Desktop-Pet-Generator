# 🐾 桌面宠物生成器

轻量级桌面宠物工具。通过可视化界面配置图标、大小、交互动作，一键生成独立运行的桌面宠物。

## 功能特性

- **可视化配置** — 图形界面设置所有参数，无需手写代码
- **多宠物同时运行** — 生成多个独立运行器，各自配置互不影响
- **自定义底色** — 输入 RGB 值设置宠物背景色，实时预览
- **GIF 动画支持** — 支持静态图片和 GIF 动画
- **双击执行** — 双击宠物可启动任意程序（.exe / .bat / .py）
- **右键菜单** — 自定义右键菜单项，快速启动常用工具
- **拖拽移动** — 左键拖拽宠物到任意位置
- **窗口层级** — 正常窗口行为，全屏应用自动遮挡

## 截图

> 截图待补充

## 快速开始

### 环境要求

- Windows 10/11
- Python 3.8+
- Pillow（`pip install Pillow`）

### 安装

```bash
git clone https://github.com/your-username/desktop-pet-generator.git
cd desktop-pet-generator
pip install Pillow
```

### 使用

1. 运行生成器：
   ```bash
   python A宠物生成.pyw
   ```

2. 在界面中配置：
   - 运行器名称和输出目录
   - 选择图标文件（PNG / JPG / GIF）
   - 设置大小和底色
   - 配置双击动作和右键菜单

3. 点击「生成宠物运行器」

4. 双击生成的 `.pyw` 文件启动宠物

## 项目结构

```
desktop-pet-generator/
├── A宠物生成.pyw       # 生成器（主程序）
├── README.md
└── examples/            # 示例配置（可选）
```

生成器会输出两个文件：
- `{名称}.json` — 配置文件
- `{名称}.pyw` — 独立运行器

## 配置说明

| 字段 | 类型 | 说明 |
|------|------|------|
| `icon` | string | 图标文件路径（相对于运行器目录或绝对路径） |
| `size` | int | 宠物显示大小，单位像素 |
| `bg_color` | [R, G, B] | 背景色，0-255 |
| `double_click` | string | 双击执行的程序路径 |
| `right_click_menu` | array | 右键菜单项 `[{label, action}]` |

### 配置示例

```json
{
  "icon": "cat.png",
  "size": 50,
  "bg_color": [255, 255, 255],
  "double_click": "C:/Program Files/Everything/Everything.exe",
  "right_click_menu": [
    {"label": "打开终端", "action": "cmd.exe"},
    {"label": "记事本", "action": "notepad.exe"}
  ]
}
```

## 交互操作

| 操作 | 效果 |
|------|------|
| 左键单击 | 将宠物置顶 |
| 左键拖拽 | 移动宠物位置 |
| 左键双击 | 执行配置的程序 |
| 右键 | 弹出自定义菜单 |

## 常见问题

**Q: 图片周围有白边？**
A: 底色 RGB 会与图片透明区域合成。将底色设为与桌面壁纸相近的颜色可减少边缘感。

**Q: 双击没反应？**
A: 检查配置的程序路径是否正确，路径含空格时不需要手动加引号。

**Q: 支持多显示器吗？**
A: 支持，宠物可以拖拽到任意显示器上。

## 技术栈

- Python 3
- tkinter（GUI）
- Pillow（图片处理）

## License

MIT
