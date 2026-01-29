#!/usr/bin/env python3
"""
使用 Dune API 获取 decoded 表的字段信息

用法:
    python fetch_decoded_schema.py <table_name>
    python fetch_decoded_schema.py polymarket_polygon.ctfexchange_evt_feecharged
    python fetch_decoded_schema.py --list-tables polymarket_polygon
    python fetch_decoded_schema.py --batch polymarket  # 批量获取某项目的常用表
"""

import os
import sys
import json
import time
import argparse
import requests
from pathlib import Path
from typing import Dict, List, Optional

# Dune API 配置
DUNE_API_BASE = "https://api.dune.com/api/v1"

# 数据文件路径
SKILL_DIR = Path(__file__).parent.parent
DATA_DIR = SKILL_DIR / "data"
DECODED_FILE = DATA_DIR / "decoded_tables.json"


def get_api_key() -> str:
    """获取 API Key"""
    # 优先从环境变量获取
    api_key = os.environ.get("DUNE_API_KEY")
    if api_key:
        return api_key
    
    # 从配置文件获取
    config_file = SKILL_DIR / ".dune_api_key"
    if config_file.exists():
        return config_file.read_text().strip()
    
    print("❌ 未找到 Dune API Key")
    print("   设置方式:")
    print("   1. 环境变量: export DUNE_API_KEY=your_key")
    print(f"   2. 配置文件: echo 'your_key' > {config_file}")
    sys.exit(1)


def execute_query(sql: str, api_key: str) -> Optional[Dict]:
    """执行 Dune SQL 查询"""
    headers = {
        "X-Dune-API-Key": api_key,
        "Content-Type": "application/json"
    }
    
    # 使用 execute-sql endpoint: POST /api/v1/sql/execute
    response = requests.post(
        f"{DUNE_API_BASE}/sql/execute",
        headers=headers,
        json={
            "sql": sql,
            "performance": "medium"
        }
    )
    
    if response.status_code not in [200, 201]:
        print(f"❌ 查询执行失败: {response.status_code}")
        print(response.text)
        return None
    
    result = response.json()
    execution_id = result.get("execution_id")
    
    if not execution_id:
        # 可能是直接返回结果
        if "result" in result:
            return result
        print("❌ 未获取到 execution_id")
        print(result)
        return None
    
    # 轮询等待结果
    print(f"⏳ 执行中... (execution_id: {execution_id})")
    
    for i in range(60):  # 最多等待 60 秒
        time.sleep(2)
        
        response = requests.get(
            f"{DUNE_API_BASE}/execution/{execution_id}/results",
            headers=headers
        )
        
        if response.status_code != 200:
            continue
        
        result = response.json()
        state = result.get("state")
        
        if state == "QUERY_STATE_COMPLETED":
            return result
        elif state in ["QUERY_STATE_FAILED", "QUERY_STATE_CANCELLED"]:
            print(f"❌ 查询失败: {result.get('error')}")
            return None
        
        if i % 5 == 0:
            print(f"   状态: {state}...")
    
    print("❌ 查询超时")
    return None


def describe_table(table_name: str, api_key: str) -> Optional[List[Dict]]:
    """获取表的字段信息"""
    # 分离 schema 和 table
    if "." in table_name:
        schema, table = table_name.split(".", 1)
    else:
        print("❌ 表名格式应为: schema.table_name")
        return None
    
    sql = f"""
    SELECT 
        column_name,
        data_type,
        is_nullable
    FROM information_schema.columns
    WHERE table_schema = '{schema}'
      AND table_name = '{table}'
    ORDER BY ordinal_position
    """
    
    result = execute_query(sql, api_key)
    
    if not result:
        return None
    
    rows = result.get("result", {}).get("rows", [])
    return rows


def list_tables(schema: str, api_key: str, pattern: str = None) -> Optional[List[str]]:
    """列出某个 schema 下的所有表"""
    sql = f"""
    SELECT table_name
    FROM information_schema.tables
    WHERE table_schema = '{schema}'
    """
    
    if pattern:
        sql += f" AND table_name LIKE '%{pattern}%'"
    
    sql += " ORDER BY table_name LIMIT 100"
    
    result = execute_query(sql, api_key)
    
    if not result:
        return None
    
    rows = result.get("result", {}).get("rows", [])
    return [row["table_name"] for row in rows]


def save_decoded_table(table_name: str, columns: List[Dict]):
    """保存 decoded 表信息到文件"""
    # 加载现有数据
    data = {}
    if DECODED_FILE.exists():
        with open(DECODED_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
    
    # 更新
    data[table_name] = {
        "columns": columns,
        "updated_at": time.strftime("%Y-%m-%d %H:%M:%S")
    }
    
    # 保存
    DATA_DIR.mkdir(exist_ok=True)
    with open(DECODED_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    
    print(f"✅ 已保存到: {DECODED_FILE}")


def format_columns(columns: List[Dict]) -> str:
    """格式化输出字段信息"""
    lines = []
    lines.append(f"\n字段列表 ({len(columns)} 个):")
    lines.append("-" * 50)
    
    for col in columns:
        name = col.get("column_name", "")
        dtype = col.get("data_type", "")
        nullable = "NULL" if col.get("is_nullable") == "YES" else "NOT NULL"
        lines.append(f"  • {name}: {dtype} ({nullable})")
    
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(
        description='Dune Decoded Table Schema Fetcher',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  %(prog)s polymarket_polygon.ctfexchange_evt_feecharged
  %(prog)s --list-tables polymarket_polygon
  %(prog)s --list-tables polymarket_polygon --pattern evt
  %(prog)s --batch polymarket_polygon --pattern evt --save
        """
    )
    parser.add_argument('table', nargs='?', help='表名 (schema.table_name)')
    parser.add_argument('--list-tables', '-l', metavar='SCHEMA', help='列出某 schema 下的表')
    parser.add_argument('--pattern', '-p', help='表名过滤模式')
    parser.add_argument('--batch', '-b', metavar='SCHEMA', help='批量获取某 schema 下的表')
    parser.add_argument('--save', '-s', action='store_true', help='保存结果到数据文件')
    parser.add_argument('--limit', type=int, default=20, help='批量获取的表数量限制')
    
    args = parser.parse_args()
    
    api_key = get_api_key()
    print(f"✅ API Key 已加载")
    
    # 列出表
    if args.list_tables:
        print(f"\n📋 列出 {args.list_tables} 下的表...")
        tables = list_tables(args.list_tables, api_key, args.pattern)
        if tables:
            print(f"\n找到 {len(tables)} 个表:")
            for t in tables:
                print(f"  • {args.list_tables}.{t}")
        return
    
    # 批量获取
    if args.batch:
        print(f"\n📦 批量获取 {args.batch} 下的表...")
        tables = list_tables(args.batch, api_key, args.pattern)
        if not tables:
            return
        
        tables = tables[:args.limit]
        print(f"将获取 {len(tables)} 个表的字段信息...\n")
        
        for table in tables:
            full_name = f"{args.batch}.{table}"
            print(f"\n{'='*60}")
            print(f"📊 {full_name}")
            
            columns = describe_table(full_name, api_key)
            if columns:
                print(format_columns(columns))
                if args.save:
                    save_decoded_table(full_name, columns)
        return
    
    # 单个表
    if args.table:
        print(f"\n📊 获取 {args.table} 的字段信息...")
        columns = describe_table(args.table, api_key)
        if columns:
            print(format_columns(columns))
            if args.save:
                save_decoded_table(args.table, columns)
    else:
        parser.print_help()


if __name__ == '__main__':
    main()
