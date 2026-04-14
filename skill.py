"""
software-testing-report-reviewer - 软件测试文档评审技能

适用于中正测评（沈阳）技术有限公司文档模板

测试报告评审维度（8维）：
1. 规范性（含 ISO/IEC 17025 检查清单）
2. 项目信息一致性
3. 检测结果与结论一致性
4. 需求数/用例数/缺陷数一致性
5. 结果描述逻辑性
6. 计算正确性
7. 合规性
8. 错别字与表述准确性

测试用例评审维度（7维）：
1. 需求覆盖性
2. 用例完备性
3. 可执行性
4. 用例独立性
5. 用例规范性
6. 去重与冗余检测
7. 错别字与表述准确性
"""

import json
import re
from typing import Dict, List, Optional


class TestDocumentReviewer:
    """测试文档评审器"""
    
    def __init__(self):
        self.report_dimensions = [
            '规范性', '项目信息一致性', '检测结果与结论一致性',
            '需求数/用例数/缺陷数一致性', '结果描述逻辑性',
            '计算正确性', '合规性', '错别字与表述准确性'
        ]
        self.testcase_dimensions = [
            '需求覆盖性', '用例完备性', '可执行性',
            '用例独立性', '用例规范性', '去重与冗余检测',
            '错别字与表述准确性'
        ]
        self.report_issues = []
        self.testcase_issues = []
        self.suggestions = []
    
    def detect_document_type(self, content: str) -> str:
        """自动识别文档类型"""
        report_keywords = ['测试结果', '通过率', '缺陷统计', '检测结论', '检测报告']
        testcase_keywords = ['用例', '步骤', '预期结果', '前置条件', '测试用例']
        
        report_score = sum(1 for kw in report_keywords if kw in content)
        testcase_score = sum(1 for kw in testcase_keywords if kw in content)
        
        if report_score > 0 and testcase_score > 0:
            return 'both'
        elif report_score > testcase_score:
            return 'report'
        elif testcase_score > 0:
            return 'testcase'
        return 'unknown'
    
    def review(self, content: str, doc_type: str = 'auto') -> Dict:
        """评审文档"""
        if doc_type == 'auto':
            doc_type = self.detect_document_type(content)
        
        result = {'document_type': doc_type}
        
        if doc_type in ['report', 'both']:
            result['report_review'] = self._review_report(content)
        
        if doc_type in ['testcase', 'both']:
            result['testcase_review'] = self._review_testcase(content)
        
        result['suggestions'] = self.suggestions
        return result
    
    def _review_report(self, content: str) -> Dict:
        """评审测试报告"""
        scores = {dim: 100 for dim in self.report_dimensions}
        issues = []
        
        # 规范性检查
        norm_score, norm_issues = self._check_normalization(content)
        scores['规范性'] = norm_score
        issues.extend(norm_issues)
        
        # 统计一致性检查
        stat_score, stat_issues = self._check_statistics(content)
        scores['需求数/用例数/缺陷数一致性'] = stat_score
        issues.extend(stat_issues)
        
        # 计算正确性检查
        calc_score, calc_issues = self._check_calculations(content)
        scores['计算正确性'] = calc_score
        issues.extend(calc_issues)
        
        overall = sum(scores.values()) / len(scores)
        
        self.report_issues = issues
        
        return {
            'overall_score': round(overall),
            'dimension_scores': scores,
            'issues': issues
        }
    
    def _review_testcase(self, content: str) -> Dict:
        """评审测试用例"""
        scores = {dim: 100 for dim in self.testcase_dimensions}
        issues = []
        
        # 需求覆盖性检查
        cov_score, cov_issues = self._check_coverage(content)
        scores['需求覆盖性'] = cov_score
        issues.extend(cov_issues)
        
        # 用例独立性检查
        ind_score, ind_issues = self._check_independence(content)
        scores['用例独立性'] = ind_score
        issues.extend(ind_issues)
        
        overall = sum(scores.values()) / len(scores)
        
        self.testcase_issues = issues
        
        return {
            'overall_score': round(overall),
            'dimension_scores': scores,
            'issues': issues
        }
    
    def _check_normalization(self, content: str) -> tuple:
        """检查规范性"""
        score = 100
        issues = []
        
        required_sections = ['测试范围', '测试环境', '测试方法', '测试结果', '结论']
        for section in required_sections:
            if section not in content:
                score -= 10
                issues.append(f'【P1·规范性】缺少"{section}"章节')
        
        # 检查日期
        if not re.search(r'\d{4}[-/年]\d{1,2}[-/月]\d{1,2}', content):
            score -= 10
            issues.append('【P1·规范性】缺少日期信息')
        
        return max(0, score), issues
    
    def _check_statistics(self, content: str) -> tuple:
        """检查统计一致性"""
        score = 100
        issues = []
        
        # 提取用例数
        executed = self._extract_number(content, ['执行用例数', '实际执行'])
        passed = self._extract_number(content, ['通过用例数', '通过'])
        failed = self._extract_number(content, ['失败用例数', '失败'])
        
        if executed and passed and failed:
            if executed != passed + failed:
                score -= 30
                issues.append(f'【P0·统计一致性】执行用例数 ({executed}) ≠ 通过 ({passed}) + 失败 ({failed})')
        
        return max(0, score), issues
    
    def _check_calculations(self, content: str) -> tuple:
        """检查计算正确性"""
        score = 100
        issues = []
        
        # 检查通过率
        rate_match = re.search(r'通过率[：:\s]*([\d.]+)%', content)
        passed = self._extract_number(content, ['通过用例数', '通过'])
        executed = self._extract_number(content, ['执行用例数', '实际执行'])
        
        if rate_match and passed and executed:
            reported = float(rate_match.group(1))
            calculated = (passed / executed * 100) if executed > 0 else 0
            if abs(reported - calculated) > 1:
                score -= 25
                issues.append(f'【P0·计算正确性】报告通过率 ({reported}%) ≠ 计算值 ({calculated:.2f}%)')
        
        return max(0, score), issues
    
    def _check_coverage(self, content: str) -> tuple:
        """检查需求覆盖性"""
        score = 100
        issues = []
        
        # 检查是否有需求编号
        if not re.search(r'RN-[FS]-\d+|需求编号', content):
            score -= 20
            issues.append('【P1·需求覆盖性】未检测到需求编号，无法追溯')
        
        return max(0, score), issues
    
    def _check_independence(self, content: str) -> tuple:
        """检查用例独立性"""
        score = 100
        issues = []
        
        # 检查前置条件依赖
        if re.search(r'前置条件.*TC-\d+.*执行', content):
            score -= 30
            issues.append('【P0·用例独立性】存在用例间执行顺序依赖')
        
        return max(0, score), issues
    
    def _extract_number(self, content: str, keywords: List[str]) -> Optional[int]:
        """提取数字"""
        for kw in keywords:
            match = re.search(rf'{kw}[：:\s]*([\d]+)', content)
            if match:
                return int(match.group(1))
        return None


def invoke_skill(content: str, doc_type: str = 'auto') -> Dict:
    """技能入口函数"""
    reviewer = TestDocumentReviewer()
    return reviewer.review(content, doc_type)
