# 礼服小绅士鼠标光标

**Tuxedo Gentleman Cursors** 是一套适用于 Windows 10 / 11 的礼服人物鼠标主题，以炭黑礼服、象牙白功能符号和香槟金细节组成 17 种指针状态。

- 项目名称与目录：`tuxedo-gentleman-cursors`
- Windows 方案名称：`TuxedoGentlemanCursors`
- 发布压缩包：`tuxedo-gentleman-cursors.zip`

![17 种指针状态](./总览.png)

## 安装与切换

### 一键安装

1. 完整解压发布压缩包，打开 `tuxedo-gentleman-cursors` 文件夹。
2. 双击 `双击安装.bat`，完成文件复制并应用指针方案。

此方式安装到当前用户的 `%LOCALAPPDATA%\Microsoft\Windows\Cursors\TuxedoGentlemanCursors`。

### INF 安装

1. 右键 `右键安装.inf`，选择「安装」。Windows 11 可先点「显示更多选项」。
2. 打开「鼠标属性 → 指针」，在方案中选择 `TuxedoGentlemanCursors` 并应用。

INF 方式将文件安装到 Windows 的 Cursors 目录，可能需要管理员权限。

恢复系统指针时，在「鼠标属性 → 指针 → 方案」选择「Windows 默认（系统方案）」并应用。

## 主题规格

| 项目 | 内容 |
| --- | --- |
| 指针状态 | 17 种，与 Windows 指针角色对应 |
| 文件格式 | 静态 `.cur`，支持透明背景 |
| 内嵌尺寸 | 32 / 48 / 64 / 128 / 256px |
| 图像编码 | 32bpp BGRA BMP 与 AND 透明掩码 |
| 设计母版 | 17 张 1024×1024 RGBA 透明 PNG |
| 点击位置 | 按箭头尖、食指尖、钢笔尖、定位针尖或功能符号中心设置 |

17 个光标共 85 档图像已通过 Windows 实际加载、图像尺寸及点击热点验证。下图为 Windows 绘制的 64 / 48 / 32px 光标，分别展示浅色和深色背景效果。

![小尺寸实际效果](./小尺寸预览.png)

## 项目文件

| 路径 | 用途 |
| --- | --- |
| `*.cur` | 17 个可安装指针文件 |
| `双击安装.bat`、`install-cursors.ps1` | 当前用户安装与应用脚本 |
| `右键安装.inf` | INF 安装入口 |
| [使用说明.txt](./使用说明.txt) | 简明安装说明 |
| [cursor_assets/masters/](./cursor_assets/masters/README.md) | PNG 设计母版与编辑说明 |
| [manifest.json](./manifest.json) | 项目标识、状态映射与热点坐标 |
| [状态映射表.csv](./状态映射表.csv) | 自动生成的状态对照表 |
| [总览.png](./总览.png) | 17 种状态总览 |
| [热点总览.png](./热点总览.png) | 红色十字标出的点击位置 |
| [小尺寸预览.png](./小尺寸预览.png) | Windows 实际渲染预览 |
| `build_cursors.py` | 生成光标、清单、对照表及大图预览 |
| `verify_cursors.py` | 验证光标及安装映射，生成小尺寸预览与验证报告 |
| `package_cursors.py` | 生成使用统一项目名称的发布压缩包 |
| `cursor_assets/validation.json` | 逐状态、逐尺寸验证报告 |

## 编辑与发布

需要 Python 和 Pillow。在项目目录执行：

```powershell
python -m pip install -r requirements.txt
python -B build_cursors.py
python -B verify_cursors.py
python -B package_cursors.py
```

更换图片时，替换 `cursor_assets/masters/` 中的同名 PNG，保持 1024×1024 RGBA 透明格式。调整点击位置时，修改 `manifest.json` 对应状态的 `hotspot_1024`；坐标原点为母版左上角，X 向右、Y 向下。

`hotspot_256` 和 `状态映射表.csv` 是自动生成的派生数据。重新导出并验证后，运行安装脚本更新已安装的方案。打包脚本生成 `tuxedo-gentleman-cursors.zip`，压缩包内的项目目录同名。

Windows 验证使用 `LoadImageW` 分别检查 85 个内嵌帧的精确热点，以及多尺寸文件的实际加载结果，并通过 `DrawIconEx` 生成小尺寸预览。系统选择其他档位并缩放时，热点可能有 1 像素的取整差异。其他系统仅执行文件结构和安装映射检查。

部分软件会自行绘制光标，这些界面可能显示应用自身的指针。
