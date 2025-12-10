import sys
import os
import requests
import gzip
import shutil
import zipfile
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLineEdit, QPushButton, QTextEdit, QLabel, QMessageBox, QProgressBar,
    QCompleter
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QStringListModel
from PyQt5.QtGui import QFont, QKeySequence


class DictDownloader(QThread):
    progress_updated = pyqtSignal(int)
    download_finished = pyqtSignal(bool, str)

    def __init__(self, url, save_path):
        super().__init__()
        self.url = url
        self.save_path = save_path

    def run(self):
        try:
            response = requests.get(self.url, stream=True)
            response.raise_for_status()

            total_size = int(response.headers.get('content-length', 0))
            downloaded_size = 0

            with open(self.save_path, 'wb') as file:
                for data in response.iter_content(chunk_size=8192):
                    downloaded_size += len(data)
                    file.write(data)

                    if total_size > 0:
                        progress = int((downloaded_size / total_size) * 100)
                        self.progress_updated.emit(progress)

            self.download_finished.emit(True, "Download completed successfully")

        except requests.exceptions.RequestException as e:
            self.download_finished.emit(False, f"Download failed: {str(e)}")
        except Exception as e:
            self.download_finished.emit(False, f"Error: {str(e)}")


class StarDictParser:
    def __init__(self, dict_dir):
        self.dict_dir = dict_dir
        self.idx_file = os.path.join(dict_dir, 'ecdict.idx')
        self.dict_file = os.path.join(dict_dir, 'ecdict.dict')
        self.words = []
        self.word_index = {}

        self.load_index()

    def load_index(self):
        try:
            # 支持多种索引文件格式：.idx.gz, .idx
            index_file = None
            if os.path.exists(self.idx_file + '.gz'):
                index_file = self.idx_file + '.gz'
                with gzip.open(index_file, 'rb') as f:
                    idx_content = f.read()
            elif os.path.exists(self.idx_file):
                index_file = self.idx_file
                with open(index_file, 'rb') as f:
                    idx_content = f.read()
            else:
                raise FileNotFoundError(f"索引文件未找到: {self.idx_file}")

            offset = 0
            while offset < len(idx_content):
                word_bytes = b''
                while offset < len(idx_content):
                    b = idx_content[offset]
                    offset += 1
                    if b == 0:
                        break
                    word_bytes += bytes([b])

                if not word_bytes:
                    break

                word = word_bytes.decode('utf-8')
                offset_bytes = idx_content[offset:offset+8]
                offset += 8

                if len(offset_bytes) < 8:
                    break

                word_offset = int.from_bytes(offset_bytes[:4], byteorder='big')
                word_length = int.from_bytes(offset_bytes[4:], byteorder='big')

                self.word_index[word] = (word_offset, word_length)
                self.words.append(word)

        except Exception as e:
            print(f"Error loading index: {e}")

    def search_word(self, word):
        word = word.strip().lower()
        if word in self.word_index:
            offset, length = self.word_index[word]
            try:
                # 支持多种词库文件格式：.dict.gz, .dict
                dict_file = None
                if os.path.exists(self.dict_file + '.gz'):
                    dict_file = self.dict_file + '.gz'
                    with gzip.open(dict_file, 'rb') as f:
                        f.seek(offset)
                        definition = f.read(length).decode('utf-8', errors='ignore')
                elif os.path.exists(self.dict_file):
                    dict_file = self.dict_file
                    with open(dict_file, 'rb') as f:
                        f.seek(offset)
                        definition = f.read(length).decode('utf-8', errors='ignore')
                else:
                    raise FileNotFoundError(f"词库文件未找到: {self.dict_file}")

                return definition
            except Exception as e:
                print(f"Error reading definition: {e}")
                return None
        return None


class OfflineDictionary(QMainWindow):

    def init_ui(self):
        self.setWindowTitle('离线英汉词典')
        self.setGeometry(100, 100, 800, 600)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QVBoxLayout(central_widget)

        search_layout = QHBoxLayout()

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText('输入英文单词查找...')
        self.search_input.setFont(QFont('Arial', 14))
        search_layout.addWidget(self.search_input)

        self.search_btn = QPushButton('查找')
        self.search_btn.setFont(QFont('Arial', 12))
        search_layout.addWidget(self.search_btn)

        self.clear_btn = QPushButton('清除')
        self.clear_btn.setFont(QFont('Arial', 12))
        search_layout.addWidget(self.clear_btn)

        main_layout.addLayout(search_layout)

        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        main_layout.addWidget(self.progress_bar)

        self.result_text = QTextEdit()
        self.result_text.setFont(QFont('Arial', 12))
        self.result_text.setReadOnly(True)
        main_layout.addWidget(self.result_text)

        self.status_label = QLabel('准备就绪')
        main_layout.addWidget(self.status_label)

        self.search_btn.clicked.connect(self.search_word)
        self.clear_btn.clicked.connect(self.clear_search)
        self.search_input.returnPressed.connect(self.search_word)

        self.search_input.textChanged.connect(self.on_search_text_changed)

        self.search_input.setContextMenuPolicy(Qt.CustomContextMenu)
        self.search_input.customContextMenuRequested.connect(self.show_context_menu)

    def setup_completer(self, words):
        model = QStringListModel()
        model.setStringList(words)
        completer = QCompleter()
        completer.setModel(model)
        completer.setCaseSensitivity(Qt.CaseInsensitive)
        self.search_input.setCompleter(completer)

    def check_and_setup_dict(self):
        if not os.path.exists(self.dict_dir):
            os.makedirs(self.dict_dir)

        idx_file = os.path.join(self.dict_dir, 'ecdict.idx.gz')
        dict_file = os.path.join(self.dict_dir, 'ecdict.dict.gz')

        if not os.path.exists(idx_file) or not os.path.exists(dict_file):
            self.download_dict()
        else:
            self.load_dict()

    def __init__(self):
        super().__init__()

        self.dict_dir = os.path.join(os.path.expanduser('~'), '.offline_dict')
        self.dict_parser = None

        # 词库下载链接列表（按优先级排序）
        # 使用 StarDict 格式的 .dict.gz 和 .idx.gz 文件
        self.dict_urls = [
            # 主链接 - GitHub 原始文件
            # 'https://raw.githubusercontent.com/skywind3000/ECDICT/master/stardict/ecdict.dict.gz',
            'https://github.com/skywind3000/ECDICT/releases/download/1.0.28/ecdict-stardict-28.zip',
            # 备用链接1 - Gitee 镜像（国内访问更快）
            'https://gitee.com/skywind3000/ECDICT/raw/master/stardict/ecdict.dict.gz',
            # 备用链接2 - JSdelivr CDN
            'https://cdn.jsdelivr.net/gh/skywind3000/ECDICT@master/stardict/ecdict.dict.gz',
            # 备用链接3 - GitHub Release 中的 StarDict 包
            'https://github.com/skywind3000/ECDICT/releases/download/1.0.0/stardict-ecdict-20170920.tar.bz2',
        ]

        self.idx_urls = [
            # 主链接 - GitHub 原始文件
            'https://raw.githubusercontent.com/skywind3000/ECDICT/master/stardict/ecdict.idx.gz',
            # 备用链接1 - Gitee 镜像（国内访问更快）
            'https://gitee.com/skywind3000/ECDICT/raw/master/stardict/ecdict.idx.gz',
            # 备用链接2 - JSdelivr CDN
            'https://cdn.jsdelivr.net/gh/skywind3000/ECDICT@master/stardict/ecdict.idx.gz',
        ]

        self.init_ui()
        self.check_and_setup_dict()

    def download_dict(self):
        reply = QMessageBox.question(
            self, '下载词库',
            '首次运行需要下载离线词库（约10MB）。是否开始下载？',
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.Yes
        )

        if reply == QMessageBox.No:
            QMessageBox.information(self, '提示', '未下载词库，将无法使用查询功能。')
            return

        self.progress_bar.setVisible(True)
        self.status_label.setText('正在下载词库...')

        # 尝试使用第一个可用的下载链接
        self.current_dict_url_index = 0
        self.current_idx_url_index = 0

        self.try_download_dict()

    def try_download_dict(self):
        """尝试使用下一个可用的下载链接下载词库文件"""
        if self.current_dict_url_index >= len(self.dict_urls):
            QMessageBox.critical(self, '下载失败', '所有词库文件下载链接都已尝试，但均失败。请检查网络连接或稍后重试。')
            self.progress_bar.setVisible(False)
            self.status_label.setText('下载失败')
            return

        dict_url = self.dict_urls[self.current_dict_url_index]
        self.status_label.setText(f'正在尝试下载词库... ({self.current_dict_url_index + 1}/{len(self.dict_urls)})')

        self.downloader = DictDownloader(dict_url, os.path.join(self.dict_dir, 'ecdict.dict.gz'))
        self.downloader.progress_updated.connect(self.update_progress)
        self.downloader.download_finished.connect(self.on_dict_download_attempted)
        self.downloader.start()

    def on_dict_download_attempted(self, success, message):
        if success:
            # 检查下载的文件是否是 ZIP 格式
            downloaded_file = os.path.join(self.dict_dir, 'ecdict.dict.gz')

            # 如果是 ZIP 文件（通过文件扩展名判断）
            if self.dict_urls[self.current_dict_url_index].lower().endswith('.zip'):
                # 重命名文件，添加 .zip 扩展名
                zip_file_path = os.path.join(self.dict_dir, 'ecdict-stardict.zip')
                os.rename(downloaded_file, zip_file_path)

                # 解压缩 ZIP 文件
                self.status_label.setText('正在解压缩词库文件...')
                if self.unzip_stardict(zip_file_path):
                    # 解压缩成功，清理 ZIP 文件
                    os.remove(zip_file_path)

                    # 不需要下载索引文件，因为 ZIP 中已经包含
                    self.progress_bar.setVisible(False)
                    QMessageBox.information(self, '下载完成', '词库下载完成，可以开始使用词典功能。')
                    self.load_dict()
                    return
                else:
                    # 解压缩失败，清理 ZIP 文件并尝试下一个链接
                    os.remove(zip_file_path)
                    QMessageBox.warning(self, '解压缩失败', 'ZIP 文件解压缩失败，将尝试下一个下载链接。')
                    self.current_dict_url_index += 1
                    self.try_download_dict()
                    return

            # 如果不是 ZIP 文件，继续下载索引文件
            self.try_download_index()
        else:
            # 当前链接下载失败，尝试下一个链接
            self.current_dict_url_index += 1
            self.try_download_dict()

    def unzip_stardict(self, zip_path):
        """解压缩 StarDict 格式的 ZIP 文件"""
        try:
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                # 找到 StarDict 格式的文件
                dict_files = []
                idx_files = []
                ifo_files = []

                for file_info in zip_ref.infolist():
                    if file_info.filename.endswith('.dict'):
                        dict_files.append(file_info.filename)
                    elif file_info.filename.endswith('.idx'):
                        idx_files.append(file_info.filename)
                    elif file_info.filename.endswith('.ifo'):
                        ifo_files.append(file_info.filename)

                if not dict_files or not idx_files:
                    raise ValueError("ZIP 文件中不包含 StarDict 格式的词库文件 (.dict 或 .idx)")

                # 解压缩主要文件
                for dict_file in dict_files:
                    zip_ref.extract(dict_file, self.dict_dir)
                    # 重命名为标准名称
                    extracted_path = os.path.join(self.dict_dir, dict_file)
                    new_path = os.path.join(self.dict_dir, 'ecdict.dict')
                    shutil.move(extracted_path, new_path)

                for idx_file in idx_files:
                    zip_ref.extract(idx_file, self.dict_dir)
                    # 重命名为标准名称
                    extracted_path = os.path.join(self.dict_dir, idx_file)
                    new_path = os.path.join(self.dict_dir, 'ecdict.idx')
                    shutil.move(extracted_path, new_path)

                # 清理临时文件和目录
                for file_info in zip_ref.infolist():
                    if file_info.is_dir():
                        dir_path = os.path.join(self.dict_dir, file_info.filename)
                        if os.path.exists(dir_path):
                            shutil.rmtree(dir_path)

                return True

        except Exception as e:
            print(f"解压缩 ZIP 文件失败: {str(e)}")
            return False

    def try_download_index(self):
        """尝试使用下一个可用的下载链接下载索引文件"""
        if self.current_idx_url_index >= len(self.idx_urls):
            QMessageBox.critical(self, '下载失败', '所有索引文件下载链接都已尝试，但均失败。请检查网络连接或稍后重试。')
            self.progress_bar.setVisible(False)
            self.status_label.setText('下载失败')
            return

        idx_url = self.idx_urls[self.current_idx_url_index]
        self.status_label.setText(f'正在尝试下载索引... ({self.current_idx_url_index + 1}/{len(self.idx_urls)})')

        self.downloader = DictDownloader(idx_url, os.path.join(self.dict_dir, 'ecdict.idx.gz'))
        self.downloader.progress_updated.connect(self.update_progress)
        self.downloader.download_finished.connect(self.on_idx_download_attempted)
        self.downloader.start()

    def on_idx_download_attempted(self, success, message):
        if success:
            # 索引文件下载成功
            self.progress_bar.setVisible(False)
            QMessageBox.information(self, '下载完成', '词库下载完成，可以开始使用词典功能。')
            self.load_dict()
        else:
            # 当前链接下载失败，尝试下一个链接
            self.current_idx_url_index += 1
            self.try_download_index()

    def update_progress(self, progress):
        self.progress_bar.setValue(progress)

    def on_dict_downloaded(self, success, message):
        if success:
            idx_url = 'https://cdn.jsdelivr.net/gh/skywind3000/ECDICT@master/stardict/ecdict.idx.gz'
            self.downloader = DictDownloader(idx_url, os.path.join(self.dict_dir, 'ecdict.idx.gz'))
            self.downloader.progress_updated.connect(self.update_progress)
            self.downloader.download_finished.connect(self.on_idx_downloaded)
            self.downloader.start()
        else:
            QMessageBox.critical(self, '下载失败', message)
            self.progress_bar.setVisible(False)
            self.status_label.setText('下载失败')

    def on_idx_downloaded(self, success, message):
        self.progress_bar.setVisible(False)
        if success:
            QMessageBox.information(self, '下载完成', '词库下载完成，可以开始使用词典功能。')
            self.load_dict()
        else:
            QMessageBox.critical(self, '下载失败', message)
            self.status_label.setText('下载失败')

    def load_dict(self):
        self.status_label.setText('正在加载词库...')
        try:
            self.dict_parser = StarDictParser(self.dict_dir)
            self.setup_completer(self.dict_parser.words)
            self.status_label.setText(f'词库加载完成，共 {len(self.dict_parser.words)} 个单词')
        except Exception as e:
            QMessageBox.critical(self, '加载失败', f'词库加载失败: {str(e)}')
            self.status_label.setText('词库加载失败')

    def search_word(self):
        word = self.search_input.text().strip()
        if not word:
            QMessageBox.warning(self, '提示', '请输入要查找的单词')
            return

        if not self.dict_parser:
            QMessageBox.critical(self, '错误', '词库未加载，请先下载词库')
            return

        self.status_label.setText(f'正在查找单词: {word}')
        definition = self.dict_parser.search_word(word)

        if definition:
            self.result_text.setText(definition)
            self.status_label.setText(f'找到单词: {word}')
        else:
            self.result_text.setText(f'未找到单词 "{word}" 的定义')
            self.status_label.setText(f'未找到单词: {word}')

    def clear_search(self):
        self.search_input.clear()
        self.result_text.clear()
        self.status_label.setText('准备就绪')

    def on_search_text_changed(self, text):
        if not text:
            self.result_text.clear()

    def show_context_menu(self, pos):
        menu = self.search_input.createStandardContextMenu()
        menu.addSeparator()

        if self.search_input.text():
            search_action = menu.addAction('查找选中内容')
            search_action.triggered.connect(self.search_word)

        menu.exec_(self.search_input.mapToGlobal(pos))

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.clear_search()
        elif event.matches(QKeySequence.Copy):
            if self.result_text.hasSelection():
                self.result_text.copy()
            else:
                super().keyPressEvent(event)
        else:
            super().keyPressEvent(event)


def main():
    app = QApplication(sys.argv)
    app.setApplicationName('Offline Dictionary')

    if not os.path.exists(os.path.join(os.path.expanduser('~'), '.offline_dict')):
        os.makedirs(os.path.join(os.path.expanduser('~'), '.offline_dict'))

    window = OfflineDictionary()
    window.show()

    sys.exit(app.exec_())


if __name__ == '__main__':
    main()