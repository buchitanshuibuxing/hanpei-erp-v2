"""browser-use 采集 Agent：自然语言任务 → AI 驱动真实浏览器 → 结果文本回流解析。"""
import asyncio
import re


def run_agent_task(task: str, llm_cfg: dict, headless: bool = True) -> dict:
    """执行 browser-use 任务（同步入口）。返回 {raw, ok}；失败抛 RuntimeError。"""
    try:
        from browser_use import Agent
    except ImportError as e:
        raise RuntimeError(f"browser-use 未安装：{e}") from e

    # 兼容 browser-use 多版本的 LLM 类导入路径
    llm_cls = None
    for path in ("browser_use.llm", "browser_use", "browser_use.llms"):
        try:
            mod = __import__(path, fromlist=["ChatOpenAI"])
            llm_cls = getattr(mod, "ChatOpenAI", None)
            if llm_cls:
                break
        except Exception:
            continue
    if llm_cls is None:
        try:
            from langchain_openai import ChatOpenAI as llm_cls  # noqa: PLC0415
        except ImportError as e:
            raise RuntimeError(f"LLM 适配类不可用：{e}") from e

    llm = llm_cls(
        model=llm_cfg.get("model", "deepseek-chat"),
        api_key=llm_cfg.get("api_key", ""),
        base_url=llm_cfg.get("api_url", "https://api.deepseek.com/v1"),
        temperature=0,
    )

    async def _run():
        agent = Agent(task=task, llm=llm)
        result = await agent.run()
        if hasattr(result, "final_result"):
            return str(result.final_result() or "")
        return str(result)

    try:
        raw = asyncio.run(asyncio.wait_for(_run(), timeout=300))
    except RuntimeError:
        # 嵌套事件循环场景
        loop = asyncio.new_event_loop()
        try:
            raw = loop.run_until_complete(asyncio.wait_for(_run(), timeout=300))
        finally:
            loop.close()
    except Exception as e:
        raise RuntimeError(f"采集任务失败：{e}") from e

    # 从 Agent 输出中抽含联系方式的行（供 smart-parse 复用）
    lines = [ln.strip() for ln in re.split(r"[\n\r]+", raw) if re.search(r"\+?\d[\d\s\-()]{7,}|facebook\.com|wa\.me", ln, re.I)]
    return {"raw": raw[:8000], "contact_lines": lines[:100], "ok": True}
