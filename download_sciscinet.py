#!/usr/bin/env python3
"""
使用HuggingFace镜像站下载SciSciNet数据
适用于国内网络环境（AutoDL等）
"""

import os
import requests
from tqdm import tqdm


class SciSciNetMirrorDownloader:
    def __init__(self, save_dir="./sciscinet_data"):
        """
        使用镜像站下载
        """
        self.save_dir = save_dir
        os.makedirs(save_dir, exist_ok=True)

        # HuggingFace镜像站列表（国内可访问）
        self.mirrors = [
            "https://hf-mirror.com",  # 官方推荐镜像
            "https://huggingface.co",  # 原站（备用）
        ]

        self.repo_path = "datasets/Northwestern-CSSI/sciscinet-v2/resolve/main"

        # 文件列表
        self.files = [
            {'name': 'sciscinet_affiliations.parquet', 'size': '5.27 MB'},
            {'name': 'sciscinet_paper_author_affiliation.parquet', 'size': '6.86 GB'},
            {'name': 'sciscinet_papers.parquet', 'size': '5.26 GB'},
            {'name': 'sciscinet_paperrefs.parquet', 'size': '19.5 GB'},
            {'name': 'sciscinet_link_patents.parquet', 'size': '330 MB'},
            {'name': 'sciscinet_paperfields.parquet', 'size': '10.6 GB'},
            {'name': 'sciscinet_fields.parquet', 'size': '41.2 kB'},
        ]

    def download_file(self, filename, mirror_url=None):
        """
        使用镜像站下载单个文件
        """
        if mirror_url is None:
            mirror_url = self.mirrors[0]

        url = f"{mirror_url}/{self.repo_path}/{filename}"
        output_path = os.path.join(self.save_dir, filename)

        # 检查文件是否已存在
        if os.path.exists(output_path):
            print(f"⚠️  文件已存在: {filename}")
            file_size = os.path.getsize(output_path)
            print(f"   当前大小: {file_size / (1024 ** 3):.2f} GB")

            user_input = input("是否重新下载? (y/n): ")
            if user_input.lower() != 'y':
                return output_path

        print(f"\n{'=' * 60}")
        print(f"下载: {filename}")
        print(f"URL: {url}")
        print(f"{'=' * 60}")

        try:
            # 发送请求，支持断点续传
            headers = {}
            mode = 'wb'

            # 如果文件部分存在，尝试断点续传
            if os.path.exists(output_path):
                file_size = os.path.getsize(output_path)
                headers['Range'] = f'bytes={file_size}-'
                mode = 'ab'
                print(f"📥 继续下载，已下载: {file_size / (1024 ** 3):.2f} GB")

            response = requests.get(url, headers=headers, stream=True, timeout=30)

            # 检查是否支持断点续传
            if response.status_code == 416:
                print("✅ 文件已完整下载")
                return output_path

            response.raise_for_status()

            # 获取文件总大小
            if 'Content-Length' in response.headers:
                total_size = int(response.headers['Content-Length'])
            else:
                total_size = 0

            # 如果是断点续传，加上已下载的大小
            if mode == 'ab':
                total_size += os.path.getsize(output_path)

            # 下载文件
            with open(output_path, mode) as f:
                with tqdm(
                        total=total_size,
                        initial=os.path.getsize(output_path) if mode == 'ab' else 0,
                        unit='B',
                        unit_scale=True,
                        desc=filename
                ) as pbar:
                    for chunk in response.iter_content(chunk_size=8192):
                        if chunk:
                            f.write(chunk)
                            pbar.update(len(chunk))

            print(f"✅ 下载成功: {filename}")
            return output_path

        except requests.exceptions.RequestException as e:
            print(f"❌ 下载失败: {e}")

            # 如果失败，尝试下一个镜像
            for mirror in self.mirrors[1:]:
                if mirror == mirror_url:
                    continue
                print(f"\n🔄 尝试使用镜像: {mirror}")
                try:
                    return self.download_file(filename, mirror_url=mirror)
                except:
                    continue

            return None

    def download_with_wget(self, filename, mirror_url=None):
        """
        使用wget命令下载（更稳定）
        """
        if mirror_url is None:
            mirror_url = self.mirrors[0]

        url = f"{mirror_url}/{self.repo_path}/{filename}"
        output_path = os.path.join(self.save_dir, filename)

        print(f"\n{'=' * 60}")
        print(f"使用wget下载: {filename}")
        print(f"{'=' * 60}")

        # wget命令：-c 断点续传, -t 重试次数, -T 超时时间
        cmd = f'wget -c -t 3 -T 30 -O "{output_path}" "{url}"'

        import subprocess
        try:
            subprocess.run(cmd, shell=True, check=True)
            print(f"✅ 下载成功: {filename}")
            return output_path
        except subprocess.CalledProcessError as e:
            print(f"❌ 下载失败: {e}")

            # 尝试其他镜像
            for mirror in self.mirrors[1:]:
                if mirror == mirror_url:
                    continue
                print(f"\n🔄 尝试使用镜像: {mirror}")
                try:
                    return self.download_with_wget(filename, mirror_url=mirror)
                except:
                    continue

            return None

    def download_with_aria2(self, filename, mirror_url=None):
        """
        使用aria2下载（多线程，最快）
        需要先安装: apt-get install aria2
        """
        if mirror_url is None:
            mirror_url = self.mirrors[0]

        url = f"{mirror_url}/{self.repo_path}/{filename}"
        output_path = os.path.join(self.save_dir, filename)

        print(f"\n{'=' * 60}")
        print(f"使用aria2下载: {filename}")
        print(f"{'=' * 60}")

        # aria2命令：-c 断点续传, -x 16线程, -s 16分片
        cmd = f'aria2c -c -x 16 -s 16 -k 1M -o "{filename}" -d "{self.save_dir}" "{url}"'

        import subprocess
        try:
            subprocess.run(cmd, shell=True, check=True)
            print(f"✅ 下载成功: {filename}")
            return output_path
        except subprocess.CalledProcessError as e:
            print(f"❌ 下载失败: {e}")
            return None

    def download_all(self, method='wget', priority_only=True):
        """
        下载所有文件

        Args:
            method: 'wget', 'aria2', 或 'requests'
            priority_only: 是否只下载核心文件
        """
        print(f"\n🚀 开始下载 SciSciNet v2 数据集")
        print(f"保存目录: {os.path.abspath(self.save_dir)}")
        print(f"下载方法: {method}")
        print(f"镜像站: {self.mirrors[0]}")

        # 选择要下载的文件
        if priority_only:
            files_to_download = self.files[:5]  # 只下载前5个核心文件
            print(f"\n只下载核心文件（5个，约32GB）")
        else:
            files_to_download = self.files
            print(f"\n下载所有文件（7个，约42GB）")

        # 显示文件列表
        print(f"\n📋 下载列表:")
        for f in files_to_download:
            print(f"  - {f['name']} ({f['size']})")

        # 确认
        user_input = input("\n确认开始下载? (y/n): ")
        if user_input.lower() != 'y':
            print("❌ 取消下载")
            return

        # 选择下载方法
        if method == 'wget':
            download_func = self.download_with_wget
        elif method == 'aria2':
            download_func = self.download_with_aria2
        else:
            download_func = self.download_file

        # 开始下载
        success = 0
        failed = 0

        for file_info in files_to_download:
            result = download_func(file_info['name'])
            if result:
                success += 1
            else:
                failed += 1
                print(f"⚠️  可以稍后重新运行脚本继续下载失败的文件")

        # 总结
        print(f"\n{'=' * 60}")
        print(f"下载完成")
        print(f"{'=' * 60}")
        print(f"✅ 成功: {success}")
        print(f"❌ 失败: {failed}")
        print(f"📁 位置: {os.path.abspath(self.save_dir)}")


def main():
    """
    主函数
    """
    print("=" * 60)
    print("SciSciNet v2 镜像站下载工具")
    print("适用于AutoDL等国内服务器")
    print("=" * 60)

    print("\n请选择操作:")
    print("1. 下载核心文件（5个，约32GB）- 使用wget")
    print("2. 下载核心文件（5个，约32GB）- 使用aria2（更快）")
    print("3. 下载所有文件（7个，约42GB）")

    choice = input("\n请选择 (1-6): ").strip()

    downloader = SciSciNetMirrorDownloader(save_dir="./sciscinet_data")

    if choice == '1':
        downloader.download_all(method='wget', priority_only=True)
    elif choice == '2':
        # 先检查aria2是否安装
        import subprocess
        try:
            subprocess.run(['which', 'aria2c'], check=True, capture_output=True)
            downloader.download_all(method='aria2', priority_only=True)
        except:
            print("\n❌ aria2未安装")
            print("请先安装: apt-get update && apt-get install -y aria2")
            print("\n是否使用wget下载? (y/n): ", end='')
            if input().lower() == 'y':
                downloader.download_all(method='wget', priority_only=True)
    elif choice == '3':
        downloader.download_all(method='wget', priority_only=False)



if __name__ == "__main__":
    main()