#!/usr/bin/env python3
"""
从 Spellbook 仓库提取所有表和字段信息，保存为 JSON 文件
运行一次即可，后续直接使用生成的数据文件

用法:
    python extract_schema.py /path/to/spellbook
    python extract_schema.py ~/cursor/spellbook
"""

import os
import sys
import json
import yaml
import glob
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime


def load_yaml_file(filepath: Path) -> Optional[Dict]:
    """加载 YAML 文件"""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    except Exception as e:
        return None


def extract_tables_from_schema(data: Dict, filepath: Path, root: Path) -> List[Dict]:
    """从 schema 文件提取表信息"""
    tables = []
    
    if not data or 'models' not in data:
        return tables
    
    rel_path = str(filepath.relative_to(root))
    
    for model in data.get('models', []):
        if not isinstance(model, dict):
            continue
        
        table_info = {
            'name': model.get('name', 'unknown'),
            'description': model.get('description', ''),
            'meta': model.get('meta', {}),
            'columns': [],
            'source_file': rel_path
        }
        
        for col in model.get('columns', []):
            if isinstance(col, dict):
                col_info = {
                    'name': col.get('name', ''),
                    'description': col.get('description', '')
                }
                table_info['columns'].append(col_info)
        
        tables.append(table_info)
    
    return tables


def extract_sources_from_schema(data: Dict, filepath: Path, root: Path) -> List[Dict]:
    """从 sources 文件提取源表信息"""
    tables = []
    
    if not data or 'sources' not in data:
        return tables
    
    rel_path = str(filepath.relative_to(root))
    
    for source in data.get('sources', []):
        if not isinstance(source, dict):
            continue
        
        source_name = source.get('name', '')
        source_desc = source.get('description', '')
        
        for table in source.get('tables', []):
            if not isinstance(table, dict):
                continue
            
            table_info = {
                'name': f"{source_name}.{table.get('name', '')}",
                'description': table.get('description', source_desc),
                'meta': {'source': source_name},
                'columns': [],
                'source_file': rel_path,
                'is_source': True
            }
            
            for col in table.get('columns', []):
                if isinstance(col, dict):
                    col_info = {
                        'name': col.get('name', ''),
                        'description': col.get('description', '')
                    }
                    table_info['columns'].append(col_info)
            
            tables.append(table_info)
    
    return tables


def scan_spellbook(root: Path) -> List[Dict]:
    """扫描整个 Spellbook 仓库"""
    all_tables = []
    
    patterns = [
        "dbt_subprojects/**/*_schema.yml",
        "dbt_subprojects/**/*schema*.yml",
        "dbt_subprojects/**/_schema.yml",
        "sources/**/*.yml",
    ]
    
    seen_files = set()
    
    for pattern in patterns:
        for filepath in root.glob(pattern):
            if filepath in seen_files:
                continue
            seen_files.add(filepath)
            
            data = load_yaml_file(filepath)
            if data:
                tables = extract_tables_from_schema(data, filepath, root)
                all_tables.extend(tables)
                
                sources = extract_sources_from_schema(data, filepath, root)
                all_tables.extend(sources)
    
    return all_tables


def build_index(tables: List[Dict]) -> Dict:
    """构建搜索索引"""
    # 按表名索引
    by_name = {}
    for t in tables:
        name = t['name'].lower()
        if name not in by_name:
            by_name[name] = []
        by_name[name].append(t)
    
    # 按领域分类
    by_sector = {}
    for t in tables:
        sector = t.get('meta', {}).get('sector', 'other')
        if sector not in by_sector:
            by_sector[sector] = []
        by_sector[sector].append(t['name'])
    
    # 按链分类
    by_chain = {}
    for t in tables:
        chains = t.get('meta', {}).get('blockchain', '')
        if isinstance(chains, str):
            for chain in chains.replace(' ', '').split(','):
                chain = chain.strip()
                if chain:
                    if chain not in by_chain:
                        by_chain[chain] = []
                    by_chain[chain].append(t['name'])
    
    return {
        'by_name': by_name,
        'by_sector': {k: list(set(v)) for k, v in by_sector.items()},
        'by_chain': {k: list(set(v)) for k, v in by_chain.items()}
    }


def main():
    if len(sys.argv) < 2:
        print("用法: python extract_schema.py /path/to/spellbook")
        sys.exit(1)
    
    root = Path(sys.argv[1]).expanduser().resolve()
    
    if not (root / "dbt_subprojects").exists():
        print(f"❌ 无效的 Spellbook 路径: {root}")
        sys.exit(1)
    
    print(f"📚 Spellbook 路径: {root}")
    print("⏳ 正在扫描 schema 文件...")
    
    tables = scan_spellbook(root)
    print(f"✅ 共找到 {len(tables)} 个表定义")
    
    # 构建索引
    print("⏳ 正在构建索引...")
    index = build_index(tables)
    
    # 输出目录
    output_dir = Path(__file__).parent.parent / "data"
    output_dir.mkdir(exist_ok=True)
    
    # 保存表数据
    tables_file = output_dir / "tables.json"
    with open(tables_file, 'w', encoding='utf-8') as f:
        json.dump({
            'extracted_at': datetime.now().isoformat(),
            'spellbook_path': str(root),
            'total_tables': len(tables),
            'tables': tables
        }, f, ensure_ascii=False, indent=2)
    print(f"✅ 表数据已保存到: {tables_file}")
    
    # 保存索引
    index_file = output_dir / "index.json"
    with open(index_file, 'w', encoding='utf-8') as f:
        json.dump({
            'extracted_at': datetime.now().isoformat(),
            'stats': {
                'total_tables': len(tables),
                'sectors': list(index['by_sector'].keys()),
                'chains': list(index['by_chain'].keys())
            },
            'index': index
        }, f, ensure_ascii=False, indent=2)
    print(f"✅ 索引已保存到: {index_file}")
    
    # 打印统计
    print(f"\n📊 统计:")
    print(f"   - 总表数: {len(tables)}")
    print(f"   - 领域数: {len(index['by_sector'])}")
    print(f"   - 链数: {len(index['by_chain'])}")
    
    print("\n✅ 完成！现在可以使用 search_schema.py 进行快速搜索")


if __name__ == '__main__':
    main()
