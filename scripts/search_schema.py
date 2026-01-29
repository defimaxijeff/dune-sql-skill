#!/usr/bin/env python3
"""
Dune SQL Schema Search Tool
搜索表、字段、协议地址（使用预提取的数据，无需依赖 Spellbook 仓库）

用法:
    python search_schema.py <关键词>              # 搜索表名或字段名
    python search_schema.py --table <表名>        # 查看表的所有字段
    python search_schema.py --protocol <协议名>   # 查看协议地址和事件
    python search_schema.py --list-tables         # 列出所有表
    python search_schema.py --list-protocols      # 列出所有协议
    python search_schema.py --sector dex          # 按领域过滤
    python search_schema.py --chain ethereum      # 按链过滤
"""

import os
import sys
import json
import argparse
from pathlib import Path
from typing import Dict, List, Any, Optional


# 数据文件路径
SKILL_DIR = Path(__file__).parent.parent
DATA_DIR = SKILL_DIR / "data"
TABLES_FILE = DATA_DIR / "tables.json"
INDEX_FILE = DATA_DIR / "index.json"
DECODED_FILE = DATA_DIR / "decoded_tables.json"
PROTOCOL_FILE = DATA_DIR / "protocol_addresses.json"


def load_data() -> tuple[List[Dict], Dict, Dict]:
    """加载预提取的数据"""
    if not TABLES_FILE.exists():
        print("❌ 数据文件不存在，请先运行提取脚本:")
        print(f"   python {SKILL_DIR}/scripts/extract_schema.py /path/to/spellbook")
        sys.exit(1)
    
    with open(TABLES_FILE, 'r', encoding='utf-8') as f:
        tables_data = json.load(f)
    
    tables = tables_data.get('tables', [])
    
    # 加载 decoded 表数据
    if DECODED_FILE.exists():
        with open(DECODED_FILE, 'r', encoding='utf-8') as f:
            decoded_data = json.load(f)
        
        # 转换为统一格式并合并
        for table_name, info in decoded_data.items():
            tables.append({
                'name': table_name,
                'description': f"Decoded event table (via Dune API)",
                'meta': {'type': 'decoded'},
                'columns': [
                    {
                        'name': col['column_name'],
                        'description': f"{col['data_type']}"
                    }
                    for col in info.get('columns', [])
                ],
                'source_file': 'decoded_tables.json',
                'is_decoded': True
            })
    
    index = {}
    if INDEX_FILE.exists():
        with open(INDEX_FILE, 'r', encoding='utf-8') as f:
            index_data = json.load(f)
            index = index_data.get('index', {})
    
    # 加载协议地址数据
    protocols = {}
    if PROTOCOL_FILE.exists():
        with open(PROTOCOL_FILE, 'r', encoding='utf-8') as f:
            protocols = json.load(f)
    
    return tables, index, protocols


def search_protocols(protocols: Dict, keyword: str) -> List[Dict]:
    """搜索协议"""
    keyword = keyword.lower()
    results = []
    
    for chain, chain_data in protocols.items():
        if chain.startswith("_"):
            continue
        if not isinstance(chain_data, dict):
            continue
        
        for proto_key, proto_data in chain_data.items():
            if not isinstance(proto_data, dict):
                continue
            
            name = proto_data.get("name", proto_key)
            if keyword in name.lower() or keyword in proto_key.lower():
                results.append({
                    "chain": chain,
                    "key": proto_key,
                    **proto_data
                })
    
    return results


def get_protocol(protocols: Dict, name: str) -> Optional[Dict]:
    """获取协议详情"""
    name_lower = name.lower()
    
    for chain, chain_data in protocols.items():
        if chain.startswith("_"):
            continue
        if not isinstance(chain_data, dict):
            continue
        
        for proto_key, proto_data in chain_data.items():
            if not isinstance(proto_data, dict):
                continue
            
            proto_name = proto_data.get("name", proto_key)
            if name_lower == proto_name.lower() or name_lower == proto_key.lower():
                return {"chain": chain, "key": proto_key, **proto_data}
    
    return None


def format_protocol_info(proto: Dict) -> str:
    """格式化协议信息"""
    lines = []
    lines.append(f"\n{'='*60}")
    lines.append(f"🏛️  协议: {proto.get('name', proto.get('key', 'Unknown'))}")
    lines.append(f"🔗 链: {proto.get('chain', 'unknown')}")
    lines.append(f"📦 类型: {proto.get('type', 'unknown')}")
    
    if proto.get('token'):
        lines.append(f"🪙 代币: {proto['token']}")
    
    if proto.get('tokens'):
        lines.append(f"🪙 代币: {', '.join(proto['tokens'])}")
    
    # 合约地址
    contracts = proto.get('contracts', {})
    program_ids = proto.get('program_ids', {})
    
    if contracts:
        lines.append(f"\n📋 合约地址 ({len(contracts)} 个):")
        lines.append("-" * 40)
        for key, info in list(contracts.items())[:15]:
            if isinstance(info, dict):
                addr = info.get('address', '')
                desc = info.get('description', '')[:50]
                lines.append(f"  • {key}: {addr}")
                if desc:
                    lines.append(f"    └─ {desc}")
            else:
                lines.append(f"  • {key}: {info}")
        if len(contracts) > 15:
            lines.append(f"  ... 还有 {len(contracts) - 15} 个")
    
    if program_ids:
        lines.append(f"\n📋 Program IDs ({len(program_ids)} 个):")
        lines.append("-" * 40)
        for key, pid in program_ids.items():
            lines.append(f"  • {key}: {pid}")
    
    # 事件
    events = proto.get('events', {})
    if events:
        lines.append(f"\n📣 事件 ({len(events)} 个):")
        lines.append("-" * 40)
        for key, info in list(events.items())[:10]:
            if isinstance(info, dict):
                topic = info.get('topic0', info.get('event_type', ''))[:50]
                sig = info.get('signature', '')[:60]
                lines.append(f"  • {key}")
                if topic:
                    lines.append(f"    topic0: {topic}...")
                if sig:
                    lines.append(f"    sig: {sig}")
        if len(events) > 10:
            lines.append(f"  ... 还有 {len(events) - 10} 个")
    
    # 示例查询
    examples = proto.get('example_queries', {})
    if examples:
        lines.append(f"\n💡 示例查询:")
        lines.append("-" * 40)
        for key, query in list(examples.items())[:2]:
            query_preview = query[:150].replace('\n', ' ')
            lines.append(f"  [{key}]")
            lines.append(f"    {query_preview}...")
    
    return '\n'.join(lines)


def list_protocols(protocols: Dict) -> None:
    """列出所有协议"""
    print(f"\n{'='*60}")
    print("📋 已保存的协议地址")
    print("="*60)
    
    total = 0
    for chain in sorted(protocols.keys()):
        if chain.startswith("_"):
            continue
        chain_data = protocols[chain]
        if not isinstance(chain_data, dict):
            continue
        
        chain_protos = []
        for key, data in chain_data.items():
            if isinstance(data, dict) and "name" in data:
                chain_protos.append({
                    "name": data.get("name", key),
                    "type": data.get("type", ""),
                    "contracts": len(data.get("contracts", {})) + len(data.get("program_ids", {})),
                    "events": len(data.get("events", {}))
                })
        
        if chain_protos:
            print(f"\n🔗 {chain.upper()} ({len(chain_protos)} 个协议)")
            print("-" * 40)
            for p in chain_protos:
                extra = []
                if p["contracts"]:
                    extra.append(f"{p['contracts']} 合约")
                if p["events"]:
                    extra.append(f"{p['events']} 事件")
                extra_str = f" ({', '.join(extra)})" if extra else ""
                print(f"  • {p['name']} [{p['type']}]{extra_str}")
            total += len(chain_protos)
    
    print(f"\n{'='*60}")
    print(f"总计: {total} 个协议")
    print("="*60)


def search_tables(tables: List[Dict], keyword: str) -> List[Dict]:
    """按关键词搜索表"""
    keyword = keyword.lower()
    results = []
    
    for table in tables:
        # 搜索表名
        if keyword in table['name'].lower():
            results.append(table)
            continue
        
        # 搜索描述
        if keyword in table.get('description', '').lower():
            results.append(table)
            continue
        
        # 搜索字段名
        for col in table.get('columns', []):
            if keyword in col['name'].lower():
                results.append(table)
                break
    
    return results


def get_table_by_name(tables: List[Dict], table_name: str) -> Optional[Dict]:
    """按表名精确查找，优先返回有字段信息的版本"""
    table_name = table_name.lower()
    
    # 精确匹配（收集所有匹配项）
    exact_matches = []
    for table in tables:
        if table['name'].lower() == table_name:
            exact_matches.append(table)
    
    # 如果有精确匹配，优先返回有字段的版本
    if exact_matches:
        # 按字段数量排序，有字段的优先
        exact_matches.sort(key=lambda t: -len(t.get('columns', [])))
        return exact_matches[0]
    
    # 匹配不含前缀的表名
    suffix_matches = []
    for table in tables:
        name_parts = table['name'].lower().split('.')
        if name_parts[-1] == table_name:
            suffix_matches.append(table)
    
    if suffix_matches:
        suffix_matches.sort(key=lambda t: -len(t.get('columns', [])))
        return suffix_matches[0]
    
    # 尝试替换 . 为 _ 查找（如 dex.trades -> dex_trades）
    table_name_underscore = table_name.replace('.', '_')
    for table in tables:
        if table['name'].lower() == table_name_underscore:
            return table
    
    # 部分匹配
    candidates = []
    for table in tables:
        name_lower = table['name'].lower()
        if name_lower.endswith(table_name) or name_lower.endswith('_' + table_name):
            candidates.append(table)
        elif table_name in name_lower:
            candidates.append(table)
    
    if candidates:
        # 按字段数量排序，然后按名称长度排序
        candidates.sort(key=lambda t: (-len(t.get('columns', [])), len(t['name'])))
        return candidates[0]
    
    return None


def filter_by_sector(tables: List[Dict], sector: str) -> List[Dict]:
    """按领域过滤"""
    sector = sector.lower()
    return [t for t in tables if t.get('meta', {}).get('sector', '').lower() == sector]


def filter_by_chain(tables: List[Dict], chain: str) -> List[Dict]:
    """按链过滤"""
    chain = chain.lower()
    results = []
    for t in tables:
        chains = t.get('meta', {}).get('blockchain', '')
        if isinstance(chains, str) and chain in chains.lower():
            results.append(t)
    return results


def format_table_info(table: Dict, verbose: bool = True) -> str:
    """格式化表信息输出"""
    lines = []
    
    lines.append(f"\n{'='*60}")
    lines.append(f"📊 表名: {table['name']}")
    
    if table.get('description'):
        desc = table['description']
        if len(desc) > 200:
            desc = desc[:200] + '...'
        lines.append(f"📝 描述: {desc}")
    
    meta = table.get('meta', {})
    if meta:
        if 'blockchain' in meta:
            lines.append(f"🔗 链: {meta['blockchain']}")
        if 'sector' in meta:
            lines.append(f"📁 领域: {meta['sector']}")
    
    if verbose and table.get('columns'):
        lines.append(f"\n字段列表 ({len(table['columns'])} 个):")
        lines.append("-" * 40)
        for col in table['columns']:
            desc = col.get('description', '')
            if desc:
                desc = desc[:60] + '...' if len(desc) > 60 else desc
                lines.append(f"  • {col['name']}: {desc}")
            else:
                lines.append(f"  • {col['name']}")
    
    lines.append(f"\n📂 来源: {table.get('source_file', 'unknown')}")
    
    return '\n'.join(lines)


def list_all_tables(tables: List[Dict], pattern: Optional[str] = None) -> None:
    """列出所有表名"""
    table_names = sorted(set(t['name'] for t in tables))
    
    if pattern:
        pattern = pattern.lower()
        table_names = [n for n in table_names if pattern in n.lower()]
    
    print(f"\n共找到 {len(table_names)} 个表:\n")
    
    # 按前缀分组
    groups = {}
    for name in table_names:
        prefix = name.split('_')[0] if '_' in name else name.split('.')[0]
        if prefix not in groups:
            groups[prefix] = []
        groups[prefix].append(name)
    
    for prefix in sorted(groups.keys()):
        print(f"\n[{prefix}]")
        for name in groups[prefix][:20]:
            print(f"  {name}")
        if len(groups[prefix]) > 20:
            print(f"  ... 还有 {len(groups[prefix]) - 20} 个")


def show_stats(tables: List[Dict], index: Dict) -> None:
    """显示统计信息"""
    print(f"\n📊 数据统计:")
    print(f"   总表数: {len(tables)}")
    
    if 'by_sector' in index:
        print(f"\n📁 领域分布:")
        for sector, names in sorted(index['by_sector'].items(), key=lambda x: -len(x[1])):
            print(f"   {sector}: {len(names)} 个表")
    
    if 'by_chain' in index:
        print(f"\n🔗 链分布 (前10):")
        chains = sorted(index['by_chain'].items(), key=lambda x: -len(x[1]))[:10]
        for chain, names in chains:
            print(f"   {chain}: {len(names)} 个表")


def main():
    parser = argparse.ArgumentParser(
        description='Dune SQL Schema Search Tool - 搜索表、字段、协议地址',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  %(prog)s trades                # 搜索包含 "trades" 的表或字段
  %(prog)s --table dex.trades    # 查看 dex.trades 表的详细字段
  %(prog)s --table erc20_polygon.evt_transfer  # 查看 decoded 表
  %(prog)s --protocol lido       # 查看 Lido 协议地址和事件
  %(prog)s --list-tables         # 列出所有表
  %(prog)s --list-tables dex     # 列出包含 "dex" 的表
  %(prog)s --list-protocols      # 列出所有已保存协议
  %(prog)s --sector dex          # 列出 dex 领域的所有表
  %(prog)s --chain ethereum      # 列出支持 ethereum 的表
  %(prog)s --stats               # 显示统计信息
        """
    )
    parser.add_argument('keyword', nargs='?', help='搜索关键词（同时搜索表和协议）')
    parser.add_argument('--table', '-t', help='查看指定表的详细信息')
    parser.add_argument('--protocol', '-p', help='查看指定协议的地址和事件')
    parser.add_argument('--list-tables', '-l', nargs='?', const='', help='列出所有表（可选过滤模式）')
    parser.add_argument('--list-protocols', '-lp', action='store_true', help='列出所有已保存的协议')
    parser.add_argument('--sector', help='按领域过滤 (dex, nft, tokens, lending...)')
    parser.add_argument('--chain', help='按链过滤 (ethereum, arbitrum, base...)')
    parser.add_argument('--stats', action='store_true', help='显示统计信息')
    parser.add_argument('--limit', type=int, default=20, help='搜索结果数量限制')
    
    args = parser.parse_args()
    
    # 加载数据
    tables, index, protocols = load_data()
    
    # 统计协议数
    proto_count = sum(
        len([k for k, v in chain_data.items() if isinstance(v, dict) and "name" in v])
        for chain, chain_data in protocols.items()
        if not chain.startswith("_") and isinstance(chain_data, dict)
    )
    
    print(f"✅ 已加载 {len(tables)} 个表定义, {proto_count} 个协议地址")
    
    # 列出协议
    if args.list_protocols:
        list_protocols(protocols)
        return
    
    # 查看协议
    if args.protocol:
        proto = get_protocol(protocols, args.protocol)
        if proto:
            print(format_protocol_info(proto))
        else:
            print(f"❌ 未找到协议: {args.protocol}")
            similar = search_protocols(protocols, args.protocol)[:5]
            if similar:
                print("\n你是否在找:")
                for p in similar:
                    print(f"  • {p.get('name', p.get('key'))} ({p.get('chain')})")
        return
    
    # 显示统计
    if args.stats:
        show_stats(tables, index)
        print(f"\n🏛️  协议数: {proto_count} 个")
        return
    
    # 按领域过滤
    if args.sector:
        tables = filter_by_sector(tables, args.sector)
        print(f"📁 领域 '{args.sector}': {len(tables)} 个表")
    
    # 按链过滤
    if args.chain:
        tables = filter_by_chain(tables, args.chain)
        print(f"🔗 链 '{args.chain}': {len(tables)} 个表")
    
    # 列出所有表
    if args.list_tables is not None:
        pattern = args.list_tables if args.list_tables else None
        list_all_tables(tables, pattern)
        return
    
    # 查看指定表
    if args.table:
        table = get_table_by_name(tables, args.table)
        if table:
            print(format_table_info(table, verbose=True))
        else:
            print(f"❌ 未找到表: {args.table}")
            similar = search_tables(tables, args.table)[:5]
            if similar:
                print("\n你是否在找:")
                for t in similar:
                    print(f"  • {t['name']}")
        return
    
    # 搜索（同时搜索表和协议）
    if args.keyword:
        table_results = search_tables(tables, args.keyword)
        proto_results = search_protocols(protocols, args.keyword)
        
        if not table_results and not proto_results:
            print(f"❌ 未找到包含 '{args.keyword}' 的结果")
            return
        
        # 显示协议结果
        if proto_results:
            print(f"\n🏛️  找到 {len(proto_results)} 个相关协议:\n")
            for proto in proto_results[:5]:
                print(f"  • {proto.get('name', proto.get('key'))} ({proto.get('chain')}) - {proto.get('type', '')}")
            if len(proto_results) > 5:
                print(f"  ... 还有 {len(proto_results) - 5} 个")
            print(f"\n  使用 --protocol <名称> 查看详情")
        
        # 显示表结果
        if table_results:
            print(f"\n📊 找到 {len(table_results)} 个相关表 (显示前 {min(len(table_results), args.limit)} 个):\n")
            
            for table in table_results[:args.limit]:
                print(format_table_info(table, verbose=False))
    else:
        parser.print_help()


if __name__ == '__main__':
    main()
