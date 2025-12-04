#!/usr/bin/env python3
"""
SciSciNet数据处理 - Warwick大学论文提取
适配实际数据集的列名结构
"""

import os
import sys
import pandas as pd
import pyarrow.parquet as pq
from pathlib import Path
import time


class WarwickDataProcessor:
    """Warwick数据处理器"""

    def __init__(self, data_dir, output_dir="warwick_data", start_year=2020, end_year=2024):
        """
        初始化

        Args:
            data_dir: SciSciNet数据目录
            output_dir: 输出目录
            start_year: 起始年份
            end_year: 结束年份
        """
        self.data_dir = data_dir
        self.output_dir = output_dir
        self.start_year = start_year
        self.end_year = end_year

        # 创建输出目录
        os.makedirs(output_dir, exist_ok=True)

        # 存储中间结果
        self.warwick_institution_ids = set()
        self.warwick_paper_ids = set()
        self.warwick_papers_df = None

        print("=" * 80)
        print("Warwick大学数据处理器")
        print("=" * 80)
        print(f"数据目录: {data_dir}")
        print(f"输出目录: {output_dir}")
        print(f"年份范围: {start_year}-{end_year}")
        print("=" * 80)

    def step1_find_warwick_institutions(self):
        """步骤1: 查找Warwick机构ID"""
        print("\n" + "=" * 80)
        print("步骤 1/7: 查找Warwick机构")
        print("=" * 80)

        file_path = os.path.join(self.data_dir, 'sciscinet_affiliations.parquet')

        if not os.path.exists(file_path):
            print(f"❌ 文件不存在: {file_path}")
            return False

        print(f"[步骤1] 查找Warwick机构ID...")

        try:
            df = pd.read_parquet(file_path)

            # 数据集使用: institution_id, display_name
            warwick = df[df['display_name'] == 'University of Warwick']

            if len(warwick) == 0:
                print("❌ 未找到Warwick机构")
                return False

            print(f"找到 {len(warwick)} 个Warwick相关机构:")
            for _, row in warwick.iterrows():
                inst_id = row['institution_id']
                inst_name = row['display_name']
                print(f"  - [{inst_id}] {inst_name}")

            # 保存机构ID
            self.warwick_institution_ids = set(warwick['institution_id'].tolist())

            print(f"\n✅ 步骤1完成: 找到 {len(self.warwick_institution_ids)} 个Warwick机构")
            return True

        except Exception as e:
            print(f"❌ 错误: {e}")
            import traceback
            traceback.print_exc()
            return False

    def step2_extract_warwick_papers(self):
        """步骤2: 提取Warwick论文"""
        print("\n" + "=" * 80)
        print("步骤 2/7: 提取Warwick论文")
        print("=" * 80)

        file_path = os.path.join(self.data_dir, 'sciscinet_paper_author_affiliation.parquet')

        if not os.path.exists(file_path):
            print(f"❌ 文件不存在: {file_path}")
            return False

        print(f"[步骤2] 从大文件中提取Warwick论文...")
        print("⚠️  这可能需要几分钟...")

        try:
            # 使用pyarrow分批读取
            parquet_file = pq.ParquetFile(file_path)
            total_rows = parquet_file.metadata.num_rows

            print(f"总记录数: {total_rows:,}")

            warwick_papers = []
            chunk_size = 500000  # 每批50万行
            processed = 0

            for batch in parquet_file.iter_batches(batch_size=chunk_size):
                df_chunk = batch.to_pandas()

                # 筛选Warwick论文 - 列名是 institutionid
                warwick_chunk = df_chunk[df_chunk['institutionid'].isin(self.warwick_institution_ids)]

                if len(warwick_chunk) > 0:
                    warwick_papers.append(warwick_chunk)

                processed += len(df_chunk)
                print(
                    f"  进度: {processed:,}/{total_rows:,} ({processed / total_rows * 100:.1f}%) - 找到 {len(warwick_chunk)} 条记录")

            if not warwick_papers:
                print("❌ 未找到Warwick论文")
                return False

            # 合并所有数据
            warwick_df = pd.concat(warwick_papers, ignore_index=True)

            # 获取论文ID列表 - 列名是 paperid
            self.warwick_paper_ids = set(warwick_df['paperid'].unique())

            print(f"\n✅ 步骤2完成: 找到 {len(self.warwick_paper_ids)} 篇Warwick论文")

            # 保存中间结果
            output_file = os.path.join(self.output_dir, 'warwick_paper_author_affiliation.csv')
            warwick_df.to_csv(output_file, index=False)
            print(f"保存到: {output_file}")

            return True

        except Exception as e:
            print(f"❌ 错误: {e}")
            import traceback
            traceback.print_exc()
            return False

    def step3_filter_by_year_and_field(self):
        """步骤3: 按年份和领域筛选"""
        print("\n" + "=" * 80)
        print("步骤 3/7: 按年份筛选")
        print("=" * 80)

        file_path = os.path.join(self.data_dir, 'sciscinet_papers.parquet')

        if not os.path.exists(file_path):
            print(f"❌ 文件不存在: {file_path}")
            return False

        print(f"[步骤3] 筛选 {self.start_year}-{self.end_year} 年份的论文...")

        try:
            # 读取论文数据
            df = pd.read_parquet(file_path)

            print(f"总论文数: {len(df):,}")

            # 筛选Warwick论文
            warwick_papers = df[df['paperid'].isin(self.warwick_paper_ids)]
            print(f"Warwick论文数: {len(warwick_papers):,}")

            # 按年份筛选
            filtered = warwick_papers[
                (warwick_papers['year'] >= self.start_year) &
                (warwick_papers['year'] <= self.end_year)
                ]

            print(f"年份筛选后: {len(filtered):,}")

            if len(filtered) == 0:
                print("❌ 筛选后无数据")
                return False

            # 更新论文ID集合
            self.warwick_paper_ids = set(filtered['paperid'].unique())
            self.warwick_papers_df = filtered

            # 显示统计信息
            print(f"\n年份分布:")
            year_counts = filtered['year'].value_counts().sort_index()
            for year, count in year_counts.items():
                print(f"  {year}: {count:,} 篇")

            print(f"\n文档类型分布:")
            doctype_counts = filtered['doctype'].value_counts()
            for doctype, count in doctype_counts.items():
                print(f"  {doctype}: {count:,} 篇")

            print(f"\n✅ 步骤3完成: 保留 {len(self.warwick_paper_ids)} 篇论文")

            # 保存筛选后的论文
            output_file = os.path.join(self.output_dir, 'warwick_papers.csv')
            filtered.to_csv(output_file, index=False)
            print(f"保存到: {output_file}")

            return True

        except Exception as e:
            print(f"❌ 错误: {e}")
            import traceback
            traceback.print_exc()
            return False

    def step4_build_citation_network(self):
        """步骤4: 构建引用网络"""
        print("\n" + "=" * 80)
        print("步骤 4/7: 构建引用网络")
        print("=" * 80)

        file_path = os.path.join(self.data_dir, 'sciscinet_paperrefs.parquet')

        if not os.path.exists(file_path):
            print(f"❌ 文件不存在: {file_path}")
            return False

        print(f"[步骤4] 提取引用关系...")
        print("⚠️  这可能需要几分钟...")

        try:
            parquet_file = pq.ParquetFile(file_path)
            total_rows = parquet_file.metadata.num_rows

            print(f"总引用记录数: {total_rows:,}")

            citation_edges = []
            chunk_size = 1000000  # 每批100万行
            processed = 0

            for batch in parquet_file.iter_batches(batch_size=chunk_size):
                df_chunk = batch.to_pandas()

                # 筛选Warwick内部引用 - 列名是 citing_paperid, cited_paperid
                warwick_citations = df_chunk[
                    df_chunk['citing_paperid'].isin(self.warwick_paper_ids) &
                    df_chunk['cited_paperid'].isin(self.warwick_paper_ids)
                    ]

                if len(warwick_citations) > 0:
                    citation_edges.append(warwick_citations[['citing_paperid', 'cited_paperid']])

                processed += len(df_chunk)
                if processed % 10000000 == 0:  # 每1000万条记录显示一次
                    print(f"  进度: {processed:,}/{total_rows:,} ({processed / total_rows * 100:.1f}%)")

            if not citation_edges:
                print("⚠️  未找到Warwick内部引用")
                # 创建空文件
                empty_df = pd.DataFrame(columns=['source', 'target'])
                output_file = os.path.join(self.output_dir, 'citation_edges.csv')
                empty_df.to_csv(output_file, index=False)
                print(f"创建空文件: {output_file}")
                return True

            # 合并所有引用关系
            all_citations = pd.concat(citation_edges, ignore_index=True)

            # 重命名列为标准的网络格式
            all_citations = all_citations.rename(columns={
                'citing_paperid': 'source',
                'cited_paperid': 'target'
            })

            print(f"\n✅ 步骤4完成: 找到 {len(all_citations)} 条引用关系")

            # 保存引用边
            output_file = os.path.join(self.output_dir, 'citation_edges.csv')
            all_citations.to_csv(output_file, index=False)
            print(f"保存到: {output_file}")

            # 创建引用节点
            if self.warwick_papers_df is not None:
                citation_nodes = self.warwick_papers_df[['paperid', 'doi', 'year', 'citation_count']].copy()
                citation_nodes = citation_nodes.rename(columns={
                    'paperid': 'id',
                    'citation_count': 'citations'
                })
                citation_nodes['type'] = 'paper'

                output_file = os.path.join(self.output_dir, 'citation_nodes.csv')
                citation_nodes.to_csv(output_file, index=False)
                print(f"保存节点到: {output_file}")

            return True

        except Exception as e:
            print(f"❌ 错误: {e}")
            import traceback
            traceback.print_exc()
            return False

    def step5_build_collaboration_network(self):
        """步骤5: 构建合作网络"""
        print("\n" + "=" * 80)
        print("步骤 5/7: 构建作者合作网络")
        print("=" * 80)

        file_path = os.path.join(self.output_dir, 'warwick_paper_author_affiliation.csv')

        if not os.path.exists(file_path):
            print(f"❌ 中间文件不存在: {file_path}")
            return False

        print(f"[步骤5] 构建作者合作关系...")

        try:
            # 读取论文-作者关系
            df = pd.read_csv(file_path)

            # 只保留筛选后的论文
            df = df[df['paperid'].isin(self.warwick_paper_ids)]

            print(f"论文-作者记录数: {len(df):,}")

            # 按论文分组，获取每篇论文的作者列表
            paper_authors = df.groupby('paperid')['authorid'].apply(list).to_dict()

            # 构建作者合作边
            collaboration_edges = []
            for paper_id, authors in paper_authors.items():
                if len(authors) < 2:
                    continue

                # 为每对作者创建合作边
                for i in range(len(authors)):
                    for j in range(i + 1, len(authors)):
                        collaboration_edges.append({
                            'author1': authors[i],
                            'author2': authors[j],
                            'paperid': paper_id
                        })

            if not collaboration_edges:
                print("⚠️  未找到合作关系")
                empty_df = pd.DataFrame(columns=['author1', 'author2', 'weight'])
                output_file = os.path.join(self.output_dir, 'collaboration_edges.csv')
                empty_df.to_csv(output_file, index=False)
                return True

            collab_df = pd.DataFrame(collaboration_edges)

            # 统计合作次数
            edge_counts = collab_df.groupby(['author1', 'author2']).size().reset_index(name='weight')

            print(f"\n✅ 步骤5完成: 找到 {len(edge_counts)} 条合作关系")

            # 保存合作边
            output_file = os.path.join(self.output_dir, 'collaboration_edges.csv')
            edge_counts.to_csv(output_file, index=False)
            print(f"保存到: {output_file}")

            # 创建作者节点
            all_authors = set(edge_counts['author1'].tolist() + edge_counts['author2'].tolist())
            author_papers = df.groupby('authorid')['paperid'].count().to_dict()

            author_nodes = pd.DataFrame([
                {
                    'id': author_id,
                    'paper_count': author_papers.get(author_id, 0)
                }
                for author_id in all_authors
            ])

            output_file = os.path.join(self.output_dir, 'author_nodes.csv')
            author_nodes.to_csv(output_file, index=False)
            print(f"保存节点到: {output_file}")

            return True

        except Exception as e:
            print(f"❌ 错误: {e}")
            import traceback
            traceback.print_exc()
            return False

    def step6_create_timeline_data(self):
        """步骤6: 创建时间线数据"""
        print("\n" + "=" * 80)
        print("步骤 6/7: 创建时间线数据")
        print("=" * 80)

        if self.warwick_papers_df is None:
            print("❌ 缺少论文数据")
            return False

        print(f"[步骤6] 生成时间线...")

        try:
            # 按年份统计论文数
            timeline = self.warwick_papers_df.groupby('year').size().reset_index(name='count')
            timeline = timeline.sort_values('year')

            print(f"\n年份统计:")
            for _, row in timeline.iterrows():
                print(f"  {row['year']}: {row['count']} 篇")

            # 保存时间线
            output_file = os.path.join(self.output_dir, 'timeline.csv')
            timeline.to_csv(output_file, index=False)

            print(f"\n✅ 步骤6完成")
            print(f"保存到: {output_file}")

            return True

        except Exception as e:
            print(f"❌ 错误: {e}")
            import traceback
            traceback.print_exc()
            return False

    def step7_generate_report(self):
        """步骤7: 生成报告"""
        print("\n" + "=" * 80)
        print("步骤 7/7: 生成统计报告")
        print("=" * 80)

        print(f"[步骤7] 生成报告...")

        try:
            report = []
            report.append("# Warwick University Computer Science Papers")
            report.append(f"\n数据时间范围: {self.start_year}-{self.end_year}\n")

            # 基本统计
            report.append("## 基本统计\n")
            report.append(f"- 总论文数: {len(self.warwick_paper_ids):,}")
            report.append(f"- Warwick机构数: {len(self.warwick_institution_ids)}")

            if self.warwick_papers_df is not None:
                report.append(f"- 平均团队规模: {self.warwick_papers_df['team_size'].mean():.2f}")
                report.append(f"- 平均引用数: {self.warwick_papers_df['citation_count'].mean():.2f}")

                # 年份分布
                report.append("\n## 年份分布\n")
                year_dist = self.warwick_papers_df['year'].value_counts().sort_index()
                for year, count in year_dist.items():
                    report.append(f"- {year}: {count:,} 篇")

                # Top被引论文
                report.append("\n## Top 10 被引论文\n")
                top_papers = self.warwick_papers_df.nlargest(10, 'citation_count')
                for i, (_, row) in enumerate(top_papers.iterrows(), 1):
                    doi = row['doi'] if pd.notna(row['doi']) else 'N/A'
                    report.append(f"{i}. DOI: {doi} - {int(row['citation_count'])} citations ({int(row['year'])})")

            # 输出文件
            report.append("\n## 输出文件\n")
            output_files = [
                'citation_nodes.csv',
                'citation_edges.csv',
                'author_nodes.csv',
                'collaboration_edges.csv',
                'timeline.csv',
                'warwick_papers.csv'
            ]

            for filename in output_files:
                file_path = os.path.join(self.output_dir, filename)
                if os.path.exists(file_path):
                    size = os.path.getsize(file_path)
                    report.append(f"- ✅ {filename} ({size:,} bytes)")
                else:
                    report.append(f"- ❌ {filename} (未生成)")

            # 保存报告
            report_text = '\n'.join(report)
            output_file = os.path.join(self.output_dir, 'REPORT.md')
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(report_text)

            print("\n" + "=" * 80)
            print(report_text)
            print("=" * 80)

            print(f"\n✅ 步骤7完成")
            print(f"报告保存到: {output_file}")

            return True

        except Exception as e:
            print(f"❌ 错误: {e}")
            import traceback
            traceback.print_exc()
            return False

    def run_all(self):
        """运行所有步骤"""
        start_time = time.time()

        steps = [
            self.step1_find_warwick_institutions,
            self.step2_extract_warwick_papers,
            self.step3_filter_by_year_and_field,
            self.step4_build_citation_network,
            self.step5_build_collaboration_network,
            self.step6_create_timeline_data,
            self.step7_generate_report,
        ]

        for i, step_func in enumerate(steps, 1):
            success = step_func()

            if not success:
                print(f"\n❌ 步骤 {i} 失败，停止处理")
                return False

        elapsed = time.time() - start_time

        print("\n" + "=" * 80)
        print("✅ 所有步骤完成！")
        print("=" * 80)
        print(f"总耗时: {elapsed:.1f} 秒")
        print(f"输出目录: {os.path.abspath(self.output_dir)}")
        print("=" * 80)

        return True


def main():
    """主函数"""
    if len(sys.argv) < 2:
        print("使用方法: python process_warwick_data_v2.py <数据目录> [输出目录] [起始年份] [结束年份]")
        print("\n示例:")
        print("  python process_warwick_data_v2.py ./sciscinet_data")
        print("  python process_warwick_data_v2.py ./sciscinet_data ./warwick_data")
        print("  python process_warwick_data_v2.py ./sciscinet_data ./warwick_data 2020 2024")
        sys.exit(1)

    data_dir = sys.argv[1]
    output_dir = sys.argv[2] if len(sys.argv) > 2 else "warwick_data"
    start_year = int(sys.argv[3]) if len(sys.argv) > 3 else 2020
    end_year = int(sys.argv[4]) if len(sys.argv) > 4 else 2024

    processor = WarwickDataProcessor(data_dir, output_dir, start_year, end_year)
    processor.run_all()


if __name__ == '__main__':
    main()