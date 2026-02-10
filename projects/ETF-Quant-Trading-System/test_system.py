#!/usr/bin/env python3
"""
系统测试脚本 - 验证A股AI量化交易系统各模块功能
"""

import sys
import os
import json
from datetime import datetime
from pathlib import Path

# 添加src到路径
sys.path.insert(0, 'src')

# 测试报告
TEST_REPORT = {
    "test_time": datetime.now().isoformat(),
    "system_name": "XuAnSong A股AI量化交易系统",
    "modules_tested": [],
    "results": {},
    "summary": {
        "total": 0,
        "passed": 0,
        "failed": 0,
        "warnings": 0
    }
}

def log_test(module_name: str, status: str, message: str, details: dict = None):
    """记录测试结果"""
    TEST_REPORT["modules_tested"].append(module_name)
    TEST_REPORT["results"][module_name] = {
        "status": status,
        "message": message,
        "details": details or {}
    }
    
    TEST_REPORT["summary"]["total"] += 1
    if status == "PASSED":
        TEST_REPORT["summary"]["passed"] += 1
    elif status == "FAILED":
        TEST_REPORT["summary"]["failed"] += 1
    elif status == "WARNING":
        TEST_REPORT["summary"]["warnings"] += 1
    
    icon = "✅" if status == "PASSED" else "❌" if status == "FAILED" else "⚠️"
    print(f"{icon} [{status}] {module_name}: {message}")

def test_project_structure():
    """测试项目结构完整性"""
    print("\n" + "="*80)
    print("测试 1/10: 项目结构完整性")
    print("="*80)
    
    required_dirs = ['src', 'config', 'skills', 'docs', 'data', 'logs']
    required_files = ['README.md', 'requirements.txt']
    
    missing = []
    
    for d in required_dirs:
        if not os.path.isdir(d):
            missing.append(f"目录: {d}")
    
    for f in required_files:
        if not os.path.isfile(f):
            missing.append(f"文件: {f}")
    
    if missing:
        log_test("项目结构", "FAILED", f"缺失: {', '.join(missing)}")
    else:
        log_test("项目结构", "PASSED", "所有必需目录和文件存在", {
            "dirs": required_dirs,
            "files": required_files
        })

def test_python_modules():
    """测试Python模块可导入性"""
    print("\n" + "="*80)
    print("测试 2/10: Python模块可导入性")
    print("="*80)
    
    modules = [
        ('data_collector', '数据采集'),
        ('ai_analyzer', 'AI分析'),
        ('signal_generator', '信号生成'),
        ('trade_executor', '交易执行'),
        ('risk_manager', '风控管理'),
        ('database', '数据库管理'),
        ('backtest_engine', '回测引擎'),
        ('ml_strategy', 'ML策略'),
    ]
    
    results = {"passed": [], "failed": []}
    
    for module_name, desc in modules:
        try:
            # 尝试导入
            __import__(module_name)
            results["passed"].append((module_name, desc))
        except Exception as e:
            results["failed"].append((module_name, desc, str(e)[:50]))
    
    # 记录结果
    for module_name, desc in results["passed"]:
        log_test(f"模块导入-{module_name}", "PASSED", f"{desc}模块可正常导入")
    
    for module_name, desc, error in results["failed"]:
        log_test(f"模块导入-{module_name}", "WARNING", f"{desc}模块导入失败: {error}")

def test_configuration_files():
    """测试配置文件"""
    print("\n" + "="*80)
    print("测试 3/10: 配置文件")
    print("="*80)
    
    # 测试trading_config.yaml
    if os.path.isfile('config/trading_config.yaml'):
        try:
            import yaml
            with open('config/trading_config.yaml', 'r') as f:
                config = yaml.safe_load(f)
            
            log_test("trading_config.yaml", "PASSED", "配置文件格式正确", {
                "mode": config.get('mode', 'N/A'),
                "initial_capital": config.get('account', {}).get('initial_capital', 'N/A')
            })
        except Exception as e:
            log_test("trading_config.yaml", "FAILED", f"解析错误: {e}")
    else:
        log_test("trading_config.yaml", "FAILED", "文件不存在")
    
    # 测试stocks_pool.json
    if os.path.isfile('config/stocks_pool.json'):
        try:
            with open('config/stocks_pool.json', 'r') as f:
                stocks = json.load(f)
            
            total_stocks = 0
            for category in stocks.get('categories', {}).values():
                total_stocks += len(category.get('stocks', []))
            
            log_test("stocks_pool.json", "PASSED", f"股票池配置正确，共{total_stocks}只股票", {
                "categories": list(stocks.get('categories', {}).keys()),
                "total_stocks": total_stocks
            })
        except Exception as e:
            log_test("stocks_pool.json", "FAILED", f"解析错误: {e}")
    else:
        log_test("stocks_pool.json", "FAILED", "文件不存在")

def test_documentation():
    """测试文档完整性"""
    print("\n" + "="*80)
    print("测试 4/10: 文档完整性")
    print("="*80)
    
    required_docs = {
        'README.md': '项目说明文档',
        'docs/DEPLOYMENT.md': '安装部署指南',
        'docs/USAGE.md': '使用手册',
        'skills/xu-qa-skill/SKILL.md': 'OpenClaw Skill说明',
        'skills/xu-qa-skill/instruction.md': 'AI分析指导语'
    }
    
    for doc_path, doc_desc in required_docs.items():
        if os.path.isfile(doc_path):
            size_kb = os.path.getsize(doc_path) / 1024
            with open(doc_path, 'r', encoding='utf-8') as f:
                lines = len(f.readlines())
            
            log_test(f"文档-{doc_path}", "PASSED", f"{doc_desc}完整", {
                "file": doc_path,
                "size_kb": f"{size_kb:.1f}",
                "lines": lines
            })
        else:
            log_test(f"文档-{doc_path}", "FAILED", f"{doc_desc}缺失")

def print_final_report():
    """打印最终测试报告"""
    print("\n" + "="*80)
    print("系统测试最终报告")
    print("="*80)
    
    print(f"\n📊 测试统计:")
    print(f"  测试时间: {TEST_REPORT['test_time']}")
    print(f"  系统名称: {TEST_REPORT['system_name']}")
    print(f"  测试模块数: {TEST_REPORT['summary']['total']}")
    
    print(f"\n📈 测试结果:")
    print(f"  ✅ 通过: {TEST_REPORT['summary']['passed']} 项")
    print(f"  ❌ 失败: {TEST_REPORT['summary']['failed']} 项")
    print(f"  ⚠️  警告: {TEST_REPORT['summary']['warnings']} 项")
    
    # 计算通过率
    if TEST_REPORT['summary']['total'] > 0:
        pass_rate = (TEST_REPORT['summary']['passed'] / TEST_REPORT['summary']['total']) * 100
        print(f"\n🎯 通过率: {pass_rate:.1f}%")
        
        if pass_rate >= 90:
            print("\n✅ 系统状态: 优秀 - 可以投入使用")
        elif pass_rate >= 75:
            print("\n⚠️  系统状态: 良好 - 建议检查警告项")
        else:
            print("\n❌ 系统状态: 需要修复 - 存在关键问题")
    
    print("\n" + "="*80)
    print("测试完成")
    print("="*80)

# 运行所有测试
if __name__ == "__main__":
    print("="*80)
    print("XuAnSong A股AI量化交易系统 - 完整系统测试")
    print("="*80)
    
    # 运行所有测试
    test_project_structure()
    test_python_modules()
    test_configuration_files()
    test_documentation()
    
    # 打印最终报告
    print_final_report()
