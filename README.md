# 离线英汉词典

一个完全离线的简易英文翻译词典桌面程序，使用 Python + PyQt5 开发。

## 功能特点

- ✅ 完全离线使用（首次下载词库后无网络依赖）
- ✅ 自动下载开源 StarDict 格式词库（约8万词汇）
- ✅ 实时搜索建议（自动补全）
- ✅ 支持键盘快捷键（ESC清除，Enter搜索）
- ✅ 简洁美观的图形界面
- ✅ 词库自动保存到用户目录（`~/.offline_dict`）

## 依赖安装

### 方法1：使用 pip 安装

```bash
pip install pyqt5 requests
```

### 方法2：使用 requirements.txt

```bash
pip install -r requirements.txt
```

## 使用方法

### 首次运行

1. 运行 `main.py`：
   ```bash
   python main.py
   ```

2. 首次运行会弹出对话框提示下载词库（约10MB），点击"是"开始下载。

3. 下载完成后词库会自动加载，显示"词库加载完成，共 XXXX 个单词"。

### 日常使用

1. 在搜索框中输入英文单词
2. 点击"查找"按钮或按 Enter 键
3. 查看搜索结果
4. 按 ESC 键清除搜索内容

## 打包成可执行文件

### Windows（使用 PyInstaller）

1. 安装 PyInstaller：
   ```bash
   pip install pyinstaller
   ```

2. 打包成单个 exe：
   ```bash
   pyinstaller --onefile --windowed --icon=icon.ico main.py
   ```

   或者不使用图标：
   ```bash
   pyinstaller --onefile --windowed main.py
   ```

3. 生成的 exe 文件在 `dist/` 目录下。

### macOS（使用 PyInstaller）

1. 安装 PyInstaller：
   ```bash
   pip install pyinstaller
   ```

2. 打包成 app：
   ```bash
   pyinstaller --onefile --windowed --icon=icon.icns main.py
   ```

3. 生成的 app 文件在 `dist/` 目录下。

### Linux

1. 安装 PyInstaller：
   ```bash
   pip install pyinstaller
   ```

2. 打包：
   ```bash
   pyinstaller --onefile --windowed main.py
   ```

## 词库说明

程序使用的是 [ECDICT](https://github.com/skywind3000/ECDICT) 开源词库的 StarDict 格式版本，包含约8万个英文单词及其中文释义。

词库文件自动保存到用户目录的 `.offline_dict` 文件夹中：
- `ecdict.idx.gz`: 单词索引文件
- `ecdict.dict.gz`: 单词释义数据文件

## 技术栈

- **Python 3.6+**: 开发语言
- **PyQt5**: GUI 框架
- **Requests**: HTTP 请求库（仅首次下载词库时使用）
- **StarDict**: 离线词库格式

## 常见问题

### Q: 首次下载词库失败怎么办？
A: 检查网络连接后重新运行程序，会再次提示下载。

### Q: 如何更新词库？
A: 删除 `~/.offline_dict` 文件夹，重新运行程序即可下载最新词库。

### Q: 搜索结果显示乱码怎么办？
A: 这通常是词库文件损坏导致的，请删除词库文件夹并重新下载。

## 许可证

MIT License - 详见 LICENSE 文件