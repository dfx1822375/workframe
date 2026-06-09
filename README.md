# Workframe

Workframe 是一个在终端中运行的本地文档阅读工具，支持 TXT、PDF、EPUB 文件。它使用 Textual TUI 展示内容，并提供 `inspect`、`pipeline`、`review` 三种工作风格界面，让阅读过程看起来更像技术工作流。

## 版本状态

当前版本为 `1.0.0`，已具备完整的本地阅读和打包使用流程：

- TXT 文本解析
- EPUB 文本解析
- PDF 文本解析
- 基础分页
- `inspect` / `pipeline` / `review` 三种伪装风格渲染
- 会话持久化辅助函数
- Textual TUI 阅读会话
- 搜索、当前命中高亮、搜索结果面板
- 书签切换和下一书签跳转
- 最近文件启动页和手动路径输入

当前交互模式以 Textual TUI 为主。双击打包后的 exe 时，如果没有传入文件路径，会先进入最近文件 / 手动路径启动页。

`EPUB` 和 `PDF` 已经接入真实解析入口，但你本地需要先安装对应依赖；如果依赖缺失，程序会给出清晰报错。

## 快速开始

推荐使用 Conda 创建独立环境：

```powershell
conda create -n workframe-tui python=3.11 -y
conda activate workframe-tui
python -m pip install -U pip
python -m pip install -e ".[dev]"
```

启动 TUI 阅读模式：

```powershell
python run_workframe.py 路径\到\文档.txt --interactive
```

也可以直接运行模块入口：

```powershell
python -m workframe.entry 路径\到\文档.txt --interactive
```

## 开发命令

首次运行前建议先创建 Conda 环境并安装依赖：

```powershell
conda create -n workframe-tui python=3.11 -y
conda activate workframe-tui
python -m pip install -U pip
python -m pip install -e ".[dev]"
```

依赖安装完成后可以运行测试：

```powershell
python -m pytest -v
```

## 在 PyCharm 中运行

1. 将 `workframe` 目录作为项目打开。
2. 选择你的 Anaconda `Python 3.11` 解释器。
3. 如果 PyCharm 没有自动识别 `src`，请将 `src` 标记为 Sources Root。
4. 推荐运行方式：

```powershell
python run_workframe.py 路径\到\文档.txt
```

这个命令会输出第一页或走非交互式输出路径。启动脚本会自动把项目下的 `src` 目录加入导入路径，但不会安装项目依赖；依赖仍需要先安装到当前激活的 Conda 环境中。

也可以这样运行：

```powershell
python -m workframe.entry 路径\到\文档.txt
```

可以附带尺寸参数：

```powershell
python run_workframe.py 路径\到\文档.txt --width 100 --height 30
```

其中 `height` 代表终端总可视高度，程序会自动为顶部状态栏、底部命令栏和状态行预留空间。

如果要进入 Textual TUI 阅读模式：

```powershell
python run_workframe.py 路径\到\文档.txt --interactive
```

这个命令会进入 Textual TUI 阅读模式。

可以直接指定伪装风格：

```powershell
python run_workframe.py 路径\到\文档.txt --interactive --skin pipeline
python run_workframe.py 路径\到\文档.txt --interactive --skin review
```

当前 Textual TUI 支持以下交互操作：

- `Right` / `n` / `j` / `PgDn`：前进到下一页；搜索激活时跳到下一页搜索结果
- `Left` / `p` / `k` / `PgUp`：回到上一页；搜索激活时跳到上一页搜索结果
- `Up` / `Down`：搜索激活时切换上一个 / 下一个命中；非搜索时滚动阅读区
- `Enter`：普通阅读时下一页；搜索结果面板打开时跳转到选中结果
- `/`：输入搜索关键词
- `c`：清除当前搜索
- `r`：打开或关闭搜索结果面板
- `s`：在 `inspect` / `pipeline` / `review` 之间循环切换风格
- `b`：切换当前页书签
- `m`：跳到下一个书签
- `Esc`：关闭当前面板
- `q`：退出并保存进度

在 Textual TUI 阅读模式中，当前快捷键由 Textual 直接处理，不需要输入命令后再按回车。

## 当前会话能力

当前版本已经支持基础会话保存：

- 退出交互模式时自动保存当前页和当前风格
- 再次打开同一路径文件时自动恢复当前页和当前风格
- 保存书签和搜索关键词
- TUI 中可以使用 `b` / `m` 管理和跳转书签
- TUI 中可以使用 `/`、`c`、`r` 搜索和查看结果列表

当前会话数据默认写入文档所在目录下的 `.workframe-session.json`。

如果你在系统终端中看到中文乱码，建议：

- 优先直接在 PyCharm 的运行窗口中启动
- 或先在 PowerShell 中执行 `chcp 65001`
- 当前版本启动时也会尝试自动切换 Windows 控制台到 UTF-8

## 当前视觉效果说明

当前版本的 `inspect` 风格不再只是简单行号，而是会把正文伪装成更像代码检查或模块审阅的结构，包含：

- 模块头
- 注释块
- 区域标记
- ANSI 终端颜色
- 固定头尾栏
- 翻页时刷新阅读区

当前已支持的风格：

- `inspect`：伪装成代码检查 / 模块阅读
- `pipeline`：伪装成构建与任务流水输出
- `review`：伪装成补丁审阅 / 变更查看

最近一轮已进一步增强 `pipeline` 和 `review` 的工作态细节，例如任务组件名、worker 标识、审阅文件路径和更像真实日志/差异输出的结构。

`--skin` 用于启动时指定默认风格，进入交互模式后仍然可以通过 `s` 键继续切换。

如果你的终端对颜色支持不好，可以附带：

```powershell
python run_workframe.py 路径\到\文档.txt --interactive --no-color
```

## 无路径启动

可以带文件路径启动：

```powershell
python run_workframe.py 路径\到\文档.txt --interactive
```

也可以不带路径启动。程序会进入 Textual 启动页，显示最近文件列表，并允许直接粘贴或拖入 `txt` / `pdf` / `epub` 文件路径。

## 最近文件记录

最近打开文件列表默认保存在：

```text
%USERPROFILE%\.workframe\recent.json
```

程序会自动记录最近使用过的文件路径，最多保留 20 条。

## 打包为 exe

打包前建议先运行发布验收：

```powershell
.\verify_release.ps1
```

该脚本会执行测试、运行 `--self-check`，并确认当前环境中可以找到 PyInstaller。

当前仓库已经提供打包脚本：

```powershell
.\build_exe.ps1
```

脚本会调用当前 Conda 环境中的 `PyInstaller` 并尝试生成：

```text
dist\workframe.exe
```

如果你希望手动打包，也可以执行：

```powershell
pyinstaller --clean --noconfirm --name workframe --onefile --paths src run_workframe.py
```

## 当前已知限制

- 部分 PDF 因字体映射或文本编码问题，提取结果可能出现乱码
- EPUB / PDF 的章节结构目前仍是基础实现
- 章节面板尚未迁移到 Textual TUI
- 书签目前支持切换和下一个书签跳转，尚未提供独立书签列表面板
- 启动失败时会尽量输出简洁错误，而不是完整 traceback
