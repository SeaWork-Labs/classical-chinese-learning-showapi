#!/usr/bin/env python3
"""
文言文沉浸式学习 - 入参校验与格式化脚本（真实调用前使用）
调用方式:
    python scripts/query_task.py --original-text "有两虎争人而斗者，管庄子将刺之。……" --aspect-ratio 3:4

职责（严格遵守）:
    仅做入参校验、数据清洗、参数格式化；
    不发起任何网络请求，不产生任何调用费用。

仅使用 Python 标准库，无需安装第三方依赖。
"""

import argparse
import json
import re

# ==================== 常量定义（与工作流入参定义保持一致） ====================
MAX_TEXT_LENGTH = 300                       # 文言文输入字数上限（工作流合规检查硬性限制）
DEFAULT_ASPECT_RATIO = "1:1"                # 默认配图比例
ALLOWED_ASPECT_RATIOS = ["1:1", "16:9", "4:3", "3:4", "9:16"]  # 配图比例可选值

# 需要清除的零宽字符（常见于网页复制的文本中）
INVISIBLE_CHARS_PATTERN = re.compile(r"[\u200b\u200c\u200d\ufeff]")
# 需要清除的空白符（含全角空格\u3000、半角空格、换行、制表符），文言文无需空白分隔
WHITESPACE_PATTERN = re.compile(r"[\s\u3000]+")
# 中文字符（用于内容合理性提醒）
CJK_CHAR_PATTERN = re.compile(r"[\u4e00-\u9fff]")


def query_task(original_text: str, aspect_ratio: str = DEFAULT_ASPECT_RATIO) -> dict:
    """
    校验并格式化"文言文沉浸式学习"任务的入参（无网络请求）

    Args:
        original_text: 用户输入的文言文全文原始内容（必填）
        aspect_ratio: 配图比例，可选 1:1、16:9、4:3、3:4、9:16，默认 1:1

    Returns:
        dict: 校验与格式化结果，结构如下：
              {
                "is_valid": bool,        # 入参整体是否通过校验
                "errors": list,          # 阻断性错误（is_valid=false 时需修正后重试）
                "warnings": list,        # 非阻断性提醒
                "cleaned_params": dict,  # 清洗格式化后的参数，可直接传给 execute_task
                "text_stats": dict       # 文本统计信息
              }
    """
    errors = []
    warnings = []

    # ---------- 1. 空值与数据清洗 ----------
    if original_text is None:
        errors.append("original_text 不能为空")
        cleaned_text = ""
    else:
        original_text = str(original_text)
        # 1.1 去除零宽字符
        text = INVISIBLE_CHARS_PATTERN.sub("", original_text)
        # 1.2 去除空白符（全角空格、半角空格、换行、制表符）
        text = WHITESPACE_PATTERN.sub("", text)
        # 1.3 去除首尾残留空白
        cleaned_text = text.strip()

        if not cleaned_text:
            errors.append("original_text 清洗后为空，请提供有效的文言文内容")

    # ---------- 2. 字数上限校验（与工作流合规检查规则一致） ----------
    char_count = len(cleaned_text)
    if cleaned_text and char_count > MAX_TEXT_LENGTH:
        errors.append(
            f"original_text 共 {char_count} 字，超出 {MAX_TEXT_LENGTH} 字上限，"
            f"将被工作流合规检查阻断，请删减后重试"
        )

    # ---------- 3. 内容合理性提醒（非阻断） ----------
    if cleaned_text and not CJK_CHAR_PATTERN.search(cleaned_text):
        warnings.append("输入中未检测到中文字符，请确认输入内容为文言文文本")

    # ---------- 4. aspect_ratio 校验与格式化 ----------
    if aspect_ratio is None or not str(aspect_ratio).strip():
        aspect_ratio = DEFAULT_ASPECT_RATIO
        warnings.append(f"aspect_ratio 未提供，已采用默认值 {DEFAULT_ASPECT_RATIO}")
    else:
        aspect_ratio = str(aspect_ratio).strip()
        if aspect_ratio not in ALLOWED_ASPECT_RATIOS:
            errors.append(
                f"aspect_ratio 取值无效: {aspect_ratio}，"
                f"可选值: {'、'.join(ALLOWED_ASPECT_RATIOS)}"
            )

    # ---------- 5. 汇总结果 ----------
    return {
        "is_valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "cleaned_params": {
            "original_text": cleaned_text,
            "aspect_ratio": aspect_ratio
        },
        "text_stats": {
            "char_count": char_count,
            "max_allowed": MAX_TEXT_LENGTH
        }
    }


def main():
    parser = argparse.ArgumentParser(
        description="文言文沉浸式学习 - 入参校验与格式化（无网络请求，不产生费用）"
    )
    parser.add_argument("--original-text", "-t", required=True,
                        help="文言文全文原始内容（限300字以内，可含注解与拼音）")
    parser.add_argument("--aspect-ratio", "-a", default=DEFAULT_ASPECT_RATIO,
                        help=f"配图比例，可选: {'、'.join(ALLOWED_ASPECT_RATIOS)}，默认 {DEFAULT_ASPECT_RATIO}")

    args = parser.parse_args()

    result = query_task(original_text=args.original_text, aspect_ratio=args.aspect_ratio)

    print(json.dumps(result, ensure_ascii=False, indent=2))

    # 校验失败时以非零退出码结束，便于上层流程判断
    if not result["is_valid"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()