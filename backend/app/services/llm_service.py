"""LLM 调用封装服务。

基于 OpenAI 兼容接口（DeepSeek 等），统一封装：
- chat_completion：对话补全
- chat_json：强制 JSON 输出并解析
- 异常处理与重试
"""
from __future__ import annotations
import json
import re
import time
from typing import Optional
from openai import OpenAI, APIError, APITimeoutError, RateLimitError
from ..config import settings
from ..utils.logger import logger


def _build_client() -> OpenAI:
    if not settings.LLM_API_KEY:
        raise RuntimeError("未配置 LLM_API_KEY，请在 .env 中设置 DeepSeek API Key")
    return OpenAI(
        api_key=settings.LLM_API_KEY,
        base_url=settings.LLM_API_BASE,
        timeout=settings.LLM_TIMEOUT,
    )


_client: Optional[OpenAI] = None


def get_client() -> OpenAI:
    global _client
    if _client is None:
        _client = _build_client()
    return _client


def _extract_json(text: str) -> str:
    """从可能包含 markdown 代码块或多余文本的输出中提取 JSON 字符串。"""
    if not text:
        return ""
    text = text.strip()
    # 去除 markdown 代码块
    fence = re.search(r"```(?:json)?\s*(.*?)```", text, re.DOTALL)
    if fence:
        text = fence.group(1).strip()
    # 找到第一个 { 到最后一个 } 之间的内容
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        text = text[start:end + 1]
    return text


def chat_json(system_prompt: str, user_prompt: str, max_retries: int = 2) -> dict:
    """调用 LLM 并解析为 JSON。失败时抛出 ValueError。

    返回 dict 包含：
      - data: 解析后的 JSON dict
      - usage: token 使用信息
      - latency_ms: 耗时
      - raw: 原始文本（调试用）
    """
    client = get_client()
    last_err: Optional[Exception] = None
    for attempt in range(max_retries + 1):
        start = time.time()
        try:
            resp = client.chat.completions.create(
                model=settings.LLM_MODEL,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=settings.LLM_TEMPERATURE,
                max_tokens=settings.LLM_MAX_TOKENS,
                response_format={"type": "json_object"},
            )
            latency_ms = int((time.time() - start) * 1000)
            raw = resp.choices[0].message.content or ""
            usage = {
                "prompt_tokens": getattr(resp.usage, "prompt_tokens", 0) if resp.usage else 0,
                "completion_tokens": getattr(resp.usage, "completion_tokens", 0) if resp.usage else 0,
                "total_tokens": getattr(resp.usage, "total_tokens", 0) if resp.usage else 0,
            }
            json_str = _extract_json(raw)
            try:
                data = json.loads(json_str)
            except json.JSONDecodeError as e:
                logger.warning(f"LLM 输出 JSON 解析失败 (attempt {attempt+1}): {e}")
                logger.debug(f"原始输出: {raw[:500]}")
                last_err = e
                if attempt < max_retries:
                    time.sleep(1)
                    continue
                raise ValueError(f"LLM 输出无法解析为 JSON: {e}\n原始输出前500字符: {raw[:500]}")
            return {"data": data, "usage": usage, "latency_ms": latency_ms, "raw": raw}
        except (APITimeoutError, RateLimitError) as e:
            logger.warning(f"LLM 调用限流/超时 (attempt {attempt+1}): {e}")
            last_err = e
            if attempt < max_retries:
                time.sleep(2 ** attempt)
                continue
            raise RuntimeError(f"LLM 调用超时或限流: {e}") from e
        except APIError as e:
            logger.error(f"LLM API 错误 (attempt {attempt+1}): {e}")
            last_err = e
            if attempt < max_retries:
                time.sleep(1)
                continue
            raise RuntimeError(f"LLM API 调用失败: {e}") from e
    raise RuntimeError(f"LLM 调用最终失败: {last_err}")


def chat_text(system_prompt: str, user_prompt: str) -> str:
    """调用 LLM 返回纯文本（不强制 JSON）。"""
    client = get_client()
    resp = client.chat.completions.create(
        model=settings.LLM_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=settings.LLM_TEMPERATURE,
        max_tokens=settings.LLM_MAX_TOKENS,
    )
    return resp.choices[0].message.content or ""


def health_check() -> dict:
    """检查 LLM 配置是否可用。"""
    if not settings.LLM_API_KEY:
        return {"available": False, "reason": "未配置 LLM_API_KEY"}
    return {
        "available": True,
        "api_base": settings.LLM_API_BASE,
        "model": settings.LLM_MODEL,
    }
