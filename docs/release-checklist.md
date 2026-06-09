# Workframe 1.0 发布检查清单

本文档用于在上传 GitHub 或发布 exe 前做最终检查。

## 环境检查

- 已激活 Conda 环境。
- Python 版本为 3.11 或更高。
- 已安装项目依赖：

```powershell
python -m pip install -e ".[dev]"
```

## 自动化检查

在项目根目录运行：

```powershell
pytest tests/test_tui_state.py tests/test_tui_app.py tests/test_tui_skins.py -q
.\verify_release.ps1
```

以上命令应全部通过。

## 手动功能检查

- 双击 exe 可以正常启动。
- 可以打开 TXT、PDF、EPUB 文件。
- 左右方向键可以翻页。
- 上下方向键在普通阅读时可以滚动。
- `/` 可以搜索关键词。
- 搜索模式下上下方向键可以切换命中项。
- 搜索命中在页面底部时可以自动滚动到位。
- `r` 可以打开和关闭搜索结果面板。
- 搜索结果面板中只有按 Enter 才会跳转。
- `s` 可以切换 `inspect`、`pipeline`、`review` 三种风格。
- `b` 可以切换书签，`m` 可以跳到下一个书签。
- 退出后再次打开同一文件可以恢复阅读进度。

## GitHub 上传检查

确认以下文件会上传：

- `README.md`
- `CHANGELOG.md`
- `LICENSE`
- `pyproject.toml`
- `run_workframe.py`
- `build_exe.ps1`
- `verify_release.ps1`
- `src/`
- `tests/`
- `docs/`

确认以下文件不会上传：

- `build/`
- `dist/`
- `*.exe`
- `*.spec`
- `__pycache__/`
- `.pytest_cache/`
- `*.egg-info/`
- `.workframe-session.json`
