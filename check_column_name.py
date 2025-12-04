#!/usr/bin/env python3
"""
检查SciSciNet数据集的列名
快速扫描所有数据文件并显示列名
"""

import os
import sys
import pandas as pd
import pyarrow.parquet as pq
from pathlib import Path


def check_parquet_columns(file_path):
    """检查Parquet文件的列名"""
    try:
        parquet_file = pq.ParquetFile(file_path)
        columns = parquet_file.schema.names
        return columns, None
    except Exception as e:
        return None, str(e)


def check_csv_columns(file_path, sep='\t'):
    """检查CSV/TSV文件的列名（只读取第一行）"""
    try:
        df = pd.read_csv(file_path, sep=sep, nrows=0)  # 只读取列名，不读取数据
        return df.columns.tolist(), None
    except Exception as e:
        return None, str(e)


def format_size(bytes):
    """格式化文件大小"""
    for unit in ['B', 'KB', 'MB', 'GB']:
        if bytes < 1024:
            return f"{bytes:.2f} {unit}"
        bytes /= 1024
    return f"{bytes:.2f} TB"


def scan_data_directory(data_dir):
    """扫描数据目录，检查所有文件的列名"""

    if not os.path.exists(data_dir):
        print(f"❌ 目录不存在: {data_dir}")
        return

    print("=" * 80)
    print(f"扫描目录: {data_dir}")
    print("=" * 80)

    # 支持的文件扩展名
    extensions = ['.parquet', '.tsv', '.csv']

    # 查找所有数据文件
    files = []
    for ext in extensions:
        files.extend(Path(data_dir).glob(f'*{ext}'))
        files.extend(Path(data_dir).glob(f'**/*{ext}'))  # 递归查找子目录

    files = sorted(set(files))  # 去重并排序

    if not files:
        print(f"❌ 未找到数据文件 (.parquet, .tsv, .csv)")
        return

    print(f"\n找到 {len(files)} 个数据文件\n")

    # 逐个检查文件
    for i, file_path in enumerate(files, 1):
        file_name = file_path.name
        file_size = format_size(file_path.stat().st_size)

        print(f"\n{'=' * 80}")
        print(f"[{i}/{len(files)}] {file_name}")
        print(f"{'=' * 80}")
        print(f"文件大小: {file_size}")
        print(f"完整路径: {file_path}")

        # 根据文件类型检查列名
        columns = None
        error = None

        if file_path.suffix == '.parquet':
            columns, error = check_parquet_columns(file_path)
        elif file_path.suffix in ['.tsv', '.csv']:
            sep = '\t' if file_path.suffix == '.tsv' else ','
            columns, error = check_csv_columns(file_path, sep)

        if error:
            print(f"❌ 读取失败: {error}")
        elif columns:
            print(f"\n列数: {len(columns)}")
            print(f"\n列名:")
            for j, col in enumerate(columns, 1):
                print(f"  {j:3d}. {col}")
        else:
            print(f"⚠️  无法读取列名")

    print("\n" + "=" * 80)
    print("扫描完成！")
    print("=" * 80)


def main():
    """主函数"""
    # 默认数据目录
    if len(sys.argv) > 1:
        data_dir = sys.argv[1]
    else:
        # 尝试几个常见位置
        possible_dirs = [
            './sciscinet_data',
            '../sciscinet_data',
        ]

        data_dir = None
        for dir_path in possible_dirs:
            if os.path.exists(dir_path):
                data_dir = dir_path
                break

        if not data_dir:
            print("使用方法: python check_column_names.py <数据目录路径>")
            print("\n示例:")
            print("  python check_column_names.py ./sciscinet_data")
            print("  python check_column_names.py /path/to/your/data")
            sys.exit(1)

    scan_data_directory(data_dir)


if __name__ == '__main__':
    main()