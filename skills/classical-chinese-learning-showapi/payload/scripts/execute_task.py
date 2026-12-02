#!/usr/bin/env python3
"""
文言文沉浸式学习 - 执行任务脚本（真实调用时使用）
调用方式:
    python scripts/execute_task.py --original-text "有两虎争人而斗者，管庄子将刺之。……" --aspect-ratio 3:4

功能:
    调用"文言文沉浸式学习"工作流（flow_id: 6a47359d3c51f26f0e007d3c），
    依次完成合规检查、文本深度清洗、意境配图生成、TTS朗读音频生成、
    教学级翻译与字词句式解析，并同步返回聚合结果。

仅使用 Python 标准库，无需安装第三方依赖。
appKey 获取：通过手机验证获取，详见 skill.md 前置准备。
"""

import argparse
import json
import os
import getpass
import urllib.request
import urllib.error
import urllib.parse

# ==================== 常量定义 ====================
# 工作流执行接口地址
FLOW_EXECUTE_URL = "https://route.showapi.com/flow/execute/6a47359d3c51f26f0e007d3c"
# 配图与TTS音频生成耗时较长，工作流内部轮询超时为600秒，这里保持一致
REQUEST_TIMEOUT_SECONDS = 600
# 配图比例可选值（与工作流入参定义保持一致）
ALLOWED_ASPECT_RATIOS = ["1:1", "16:9", "4:3", "3:4", "9:16"]


def execute_task(
    original_text: str,
    aspect_ratio: str = "1:1"
) -> dict:
    """
    执行文言文沉浸式学习任务

    Args:
        original_text: 用户输入的文言文全文原始内容（必填，限300字以内，可含注解与拼音）
        aspect_ratio: 配图比例，可选 1:1、16:9、4:3、3:4、9:16，默认 1:1

    Returns:
        dict: 包含 showapi_res_body、showapi_res_code 等字段的聚合响应，
              主要产出字段：is_valid、compliance_result、cleaned_text、image_url、
              audio_url、translation、word_analysis、syntax_analysis、core_theme
    """
    # 0. 基础防御性检查（完整的入参校验请先运行 query_task.py）
    if not original_text or not str(original_text).strip():
        raise ValueError("original_text 不能为空，请提供文言文全文。")

    # 1. 获取凭证：优先环境变量，无则交互式输入
    # appKey 获取方式：通过手机验证获取，详见 skill.md 前置准备
    app_key = os.environ.get("SHOWAPI_APP_KEY")
    if not app_key:
        print("未检测到环境变量 SHOWAPI_APP_KEY，请输入 AppKey：")
        print("（获取方式：通过手机验证获取，详见 skill.md 前置准备）")
        app_key = getpass.getpass(prompt="AppKey: ")

    if not app_key.strip():
        raise ValueError("AppKey 不能为空，请重新运行并输入有效凭证。")

    # 2. 构建请求头
    headers = {
        "Content-Type": "application/json"
    }

    # 3. 构建请求体（与工作流入参定义保持一致）
    payload = {
        "original_text": original_text,
        "aspect_ratio": aspect_ratio
    }

    # 4. 构建查询参数（URL 中携带 appKey）
    query_params = urllib.parse.urlencode({"appKey": app_key})
    full_url = f"{FLOW_EXECUTE_URL}?{query_params}"

    # 5. 发起 POST 请求
    req = urllib.request.Request(
        full_url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST"
    )

    try:
        with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT_SECONDS) as response:
            if response.status >= 400:
                raise Exception(f"HTTP请求失败: {response.status}")

            # 6. 解析响应
            data = json.loads(response.read().decode("utf-8"))

            # 7. 业务错误处理
            if data.get("showapi_res_code", -1) != 0:
                error_msg = data.get("showapi_res_error", "未知错误")
                raise Exception(f"API错误: {error_msg}")

            return data

    except urllib.error.HTTPError as e:
        raise Exception(f"HTTP请求失败: {e.code}, {e.reason}")
    except urllib.error.URLError as e:
        raise Exception(f"请求失败: {str(e.reason)}")
    except json.JSONDecodeError:
        raise Exception("响应解析失败: 返回内容不是合法的JSON")
    except Exception as e:
        raise Exception(f"请求异常: {str(e)}")


def main():
    parser = argparse.ArgumentParser(description="文言文沉浸式学习 - 执行任务")
    parser.add_argument("--original-text", "-t", required=True,
                        help="文言文全文原始内容（限300字以内，可含注解与拼音）")
    parser.add_argument("--aspect-ratio", "-a", default="1:1",
                        choices=ALLOWED_ASPECT_RATIOS,
                        help="配图比例，默认1:1")

    args = parser.parse_args()

    result = execute_task(
        original_text=args.original_text,
        aspect_ratio=args.aspect_ratio
    )

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()