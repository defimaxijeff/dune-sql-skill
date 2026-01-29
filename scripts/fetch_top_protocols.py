#!/usr/bin/env python3
"""
批量获取 DeFiLlama Top DeFi 协议的 Dune decoded 表

用法:
    python fetch_top_protocols.py --top 100
    python fetch_top_protocols.py --top 300 --chains ethereum,polygon
"""

import os
import sys
import json
import time
import argparse
import requests
from pathlib import Path
from typing import Dict, List, Optional, Set
from concurrent.futures import ThreadPoolExecutor

# Dune API 配置
DUNE_API_BASE = "https://api.dune.com/api/v1"
DEFILLAMA_API = "https://api.llama.fi/protocols"

# 数据文件路径
SKILL_DIR = Path(__file__).parent.parent
DATA_DIR = SKILL_DIR / "data"
DECODED_FILE = DATA_DIR / "decoded_tables.json"
PROTOCOLS_FILE = DATA_DIR / "protocols_mapping.json"

# 链名映射 (DeFiLlama -> Dune)
CHAIN_MAPPING = {
    "ethereum": "ethereum",
    "arbitrum": "arbitrum",
    "optimism": "optimism",
    "polygon": "polygon",
    "binance": "bnb",
    "bsc": "bnb",
    "bnb": "bnb",
    "avalanche": "avalanche_c",
    "fantom": "fantom",
    "gnosis": "gnosis",
    "xdai": "gnosis",
    "base": "base",
    "zksync": "zksync",
    "linea": "linea",
    "scroll": "scroll",
    "blast": "blast",
    "mantle": "mantle",
    "celo": "celo",
    "solana": "solana",
}

# 协议名映射 (DeFiLlama slug -> Dune schema 前缀)
PROTOCOL_MAPPING = {
    "aave-v3": ["aave_v3", "aave"],
    "aave-v2": ["aave_v2", "aave"],
    "lido": ["lido"],
    "uniswap-v3": ["uniswap_v3", "uniswap"],
    "uniswap-v2": ["uniswap_v2", "uniswap"],
    "uniswap-v4": ["uniswap_v4"],
    "curve-dex": ["curvefi", "curve"],
    "compound-v3": ["compound_v3", "compound"],
    "compound-v2": ["compound_v2", "compound"],
    "maker": ["maker", "makerdao"],
    "pancakeswap-amm": ["pancakeswap", "pancakeswap_v2", "pancakeswap_v3"],
    "sushiswap": ["sushiswap", "sushi"],
    "balancer-v2": ["balancer_v2", "balancer"],
    "yearn-finance": ["yearn"],
    "convex-finance": ["convex"],
    "frax": ["frax", "fraxlend"],
    "gmx": ["gmx"],
    "synthetix": ["synthetix"],
    "dydx": ["dydx"],
    "1inch-network": ["oneinch", "1inch"],
    "paraswap": ["paraswap"],
    "0x-protocol": ["zeroex"],
    "kyberswap": ["kyberswap"],
    "pendle": ["pendle"],
    "morpho": ["morpho"],
    "venus-core-pool": ["venus"],
    "sparklend": ["spark", "sparklend"],
    "radiant-v2": ["radiant"],
    "benqi-lending": ["benqi"],
    "trader-joe": ["trader_joe"],
    "quickswap": ["quickswap"],
    "velodrome": ["velodrome"],
    "aerodrome": ["aerodrome"],
    "camelot": ["camelot"],
    "gains-network": ["gains"],
    "level-finance": ["level"],
    "mux-protocol": ["mux"],
    "ribbon-finance": ["ribbon"],
    "tornado-cash": ["tornado_cash"],
    "hop-protocol": ["hop_protocol"],
    "stargate": ["stargate"],
    "synapse": ["synapse"],
    "across": ["across"],
    "multichain": ["multichain"],
    "celer-cbridge": ["celer"],
    "wormhole": ["wormhole"],
    "layerzero": ["layerzero"],
    "eigenlayer": ["eigenlayer"],
    "ether.fi-stake": ["etherfi", "ether_fi"],
    "renzo": ["renzo"],
    "kelp": ["kelp"],
    "rocket-pool": ["rocketpool", "rocket_pool"],
    "stakewise-v2": ["stakewise"],
    "opensea": ["opensea"],
    "blur": ["blur"],
    "looksrare": ["looksrare"],
    "x2y2": ["x2y2"],
    "sudoswap": ["sudoswap"],
    "nftx": ["nftx"],
    "bend-dao": ["benddao", "bend_dao"],
    "angle": ["angle"],
    "liquity": ["liquity"],
    "reflexer": ["reflexer"],
    "rai-finance": ["rai"],
    "alchemix": ["alchemix"],
    "abracadabra": ["abracadabra"],
    "olympus-dao": ["olympusdao", "olympus"],
    "tokemak": ["tokemak"],
    "instadapp": ["instadapp"],
    "defisaver": ["defisaver"],
    "safe": ["safe", "gnosis_safe"],
    "polymarket": ["polymarket"],
}


def get_api_key() -> str:
    """获取 API Key"""
    api_key = os.environ.get("DUNE_API_KEY")
    if api_key:
        return api_key
    
    config_file = SKILL_DIR / ".dune_api_key"
    if config_file.exists():
        return config_file.read_text().strip()
    
    print("❌ 未找到 Dune API Key")
    sys.exit(1)


def fetch_defillama_protocols(top_n: int = 300) -> List[Dict]:
    """获取 DeFiLlama Top 协议"""
    print(f"📡 获取 DeFiLlama Top {top_n} 协议...")
    
    response = requests.get(DEFILLAMA_API, timeout=30)
    if response.status_code != 200:
        print(f"❌ 获取失败: {response.status_code}")
        return []
    
    data = response.json()
    sorted_protocols = sorted(data, key=lambda x: x.get('tvl', 0) or 0, reverse=True)
    
    return sorted_protocols[:top_n]


def get_dune_schemas(protocol_slug: str) -> List[str]:
    """获取协议对应的 Dune schema 名称"""
    # 先查找映射
    if protocol_slug in PROTOCOL_MAPPING:
        return PROTOCOL_MAPPING[protocol_slug]
    
    # 尝试通用转换
    name = protocol_slug.replace("-", "_").replace(".", "_").lower()
    return [name]


def execute_query(sql: str, api_key: str) -> Optional[Dict]:
    """执行 Dune SQL 查询"""
    headers = {
        "X-Dune-API-Key": api_key,
        "Content-Type": "application/json"
    }
    
    response = requests.post(
        f"{DUNE_API_BASE}/sql/execute",
        headers=headers,
        json={"sql": sql, "performance": "medium"},
        timeout=30
    )
    
    if response.status_code not in [200, 201]:
        return None
    
    result = response.json()
    execution_id = result.get("execution_id")
    
    if not execution_id:
        if "result" in result:
            return result
        return None
    
    # 轮询等待结果
    for i in range(30):
        time.sleep(2)
        
        response = requests.get(
            f"{DUNE_API_BASE}/execution/{execution_id}/results",
            headers=headers,
            timeout=30
        )
        
        if response.status_code != 200:
            continue
        
        result = response.json()
        state = result.get("state")
        
        if state == "QUERY_STATE_COMPLETED":
            return result
        elif state in ["QUERY_STATE_FAILED", "QUERY_STATE_CANCELLED"]:
            return None
    
    return None


def list_protocol_tables(schema_prefix: str, chain: str, api_key: str) -> List[str]:
    """列出协议的所有事件表"""
    full_schema = f"{schema_prefix}_{chain}"
    
    sql = f"""
    SELECT table_name
    FROM information_schema.tables
    WHERE table_schema = '{full_schema}'
      AND table_name LIKE '%evt%'
    ORDER BY table_name
    LIMIT 50
    """
    
    result = execute_query(sql, api_key)
    if not result:
        return []
    
    rows = result.get("result", {}).get("rows", [])
    return [f"{full_schema}.{row['table_name']}" for row in rows]


def get_table_columns(table_name: str, api_key: str) -> List[Dict]:
    """获取表的字段信息"""
    if "." not in table_name:
        return []
    
    schema, table = table_name.split(".", 1)
    
    sql = f"""
    SELECT column_name, data_type, is_nullable
    FROM information_schema.columns
    WHERE table_schema = '{schema}'
      AND table_name = '{table}'
    ORDER BY ordinal_position
    """
    
    result = execute_query(sql, api_key)
    if not result:
        return []
    
    return result.get("result", {}).get("rows", [])


def save_decoded_table(table_name: str, columns: List[Dict]):
    """保存 decoded 表信息"""
    data = {}
    if DECODED_FILE.exists():
        with open(DECODED_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
    
    data[table_name] = {
        "columns": columns,
        "updated_at": time.strftime("%Y-%m-%d %H:%M:%S")
    }
    
    DATA_DIR.mkdir(exist_ok=True)
    with open(DECODED_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def process_protocol(protocol: Dict, chains: List[str], api_key: str) -> Dict:
    """处理单个协议"""
    slug = protocol.get('slug', '')
    name = protocol.get('name', '')
    protocol_chains = [c.lower() for c in protocol.get('chains', [])]
    
    schemas = get_dune_schemas(slug)
    tables_found = []
    
    for schema in schemas:
        for chain in chains:
            dune_chain = CHAIN_MAPPING.get(chain, chain)
            
            # 检查协议是否在该链上
            if chain not in protocol_chains and dune_chain not in protocol_chains:
                continue
            
            tables = list_protocol_tables(schema, dune_chain, api_key)
            
            for table in tables[:10]:  # 每个协议每条链最多取 10 个表
                columns = get_table_columns(table, api_key)
                if columns:
                    save_decoded_table(table, columns)
                    tables_found.append(table)
                    time.sleep(0.5)  # 避免 rate limit
    
    return {
        'name': name,
        'slug': slug,
        'tables': tables_found
    }


def main():
    parser = argparse.ArgumentParser(description='批量获取 DeFi 协议 decoded 表')
    parser.add_argument('--top', type=int, default=100, help='获取前 N 个协议')
    parser.add_argument('--chains', default='ethereum,arbitrum,optimism,polygon,base',
                        help='要获取的链，逗号分隔')
    parser.add_argument('--skip-existing', action='store_true', help='跳过已有的表')
    parser.add_argument('--start-from', type=int, default=1, help='从第 N 个协议开始')
    
    args = parser.parse_args()
    
    api_key = get_api_key()
    print(f"✅ API Key 已加载")
    
    chains = [c.strip().lower() for c in args.chains.split(',')]
    print(f"📋 目标链: {chains}")
    
    # 获取协议列表
    protocols = fetch_defillama_protocols(args.top)
    print(f"✅ 获取到 {len(protocols)} 个协议")
    
    # 加载已有数据
    existing_tables = set()
    if args.skip_existing and DECODED_FILE.exists():
        with open(DECODED_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
            existing_tables = set(data.keys())
        print(f"📦 已有 {len(existing_tables)} 个表")
    
    # 处理每个协议
    results = []
    total_tables = 0
    
    for i, protocol in enumerate(protocols[args.start_from - 1:], args.start_from):
        name = protocol.get('name', '')
        slug = protocol.get('slug', '')
        tvl = protocol.get('tvl', 0) or 0
        
        print(f"\n[{i}/{len(protocols)}] {name} (TVL: ${tvl/1e9:.2f}B)")
        
        result = process_protocol(protocol, chains, api_key)
        
        if result['tables']:
            print(f"   ✅ 找到 {len(result['tables'])} 个表")
            total_tables += len(result['tables'])
            results.append(result)
        else:
            print(f"   ⚠️ 未找到表")
        
        # 每 10 个协议暂停一下
        if i % 10 == 0:
            print(f"\n📊 进度: {i}/{len(protocols)}, 累计表数: {total_tables}")
            time.sleep(2)
    
    # 保存协议映射
    PROTOCOLS_FILE.parent.mkdir(exist_ok=True)
    with open(PROTOCOLS_FILE, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    
    print(f"\n{'='*60}")
    print(f"✅ 完成!")
    print(f"   - 处理协议数: {len(results)}")
    print(f"   - 获取表数: {total_tables}")
    print(f"   - 数据文件: {DECODED_FILE}")


if __name__ == '__main__':
    main()
