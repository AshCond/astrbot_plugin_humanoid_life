"""v4.5.2：ASO 模拟触发不进入市场版的真实用户账本。"""
from __future__ import annotations

import asyncio
import json
import tempfile
import unittest
from pathlib import Path

from .test_main_integration import (
    FakeContext,
    FakeEvent,
    FakePersonaManager,
    FakeProvider,
    FakeProviderRequest,
    GOOD_SCHEDULE,
    SKIP_REASON,
    fake_persona,
    injected_text,
    main_module,
)


@unittest.skipIf(main_module is None, SKIP_REASON)
class MarketSimulatedIsolationTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.provider = FakeProvider("p1", reply=GOOD_SCHEDULE)
        self.ctx = FakeContext(
            chat_providers=[self.provider],
            persona_manager=FakePersonaManager(default=fake_persona("Alice", "Default persona")),
        )
        self.raw = {
            "timezone_city": "北京",
            "schedule_provider_name": "p1",
            "admin_qq": ["10001"],
            "state_flush_interval_seconds": 1,
        }
        main_module.get_astrbot_data_path = lambda: str(self.tmp)
        self.star = main_module.HumanoidCore(self.ctx, self.raw)
        await self.star.initialize()
        self.core = await self.star._core_for_event(FakeEvent("setup", self_id="99999"))

    async def asyncTearDown(self) -> None:
        await self.star.terminate()

    def _sim(self, text="【起念背景】想问问 TA 到家没有"):
        ev = FakeEvent(text, sender="10001")
        ev.set_extra("_aso_simulated", True)
        ev.set_extra("_aso_sim_meta", {"summary": "想问问 TA 到家没有", "kind": "care"})
        return ev

    async def test_on_message_skips_simulated_real_ledger(self):
        await self.star.on_message(FakeEvent("你好呀", sender="10001"))
        await asyncio.sleep(0.02)
        uid = "10001"
        before = dict(self.core.mood.profile(uid) or {})
        rel_before = json.dumps(
            self.core._scope.peek_user(uid, "relationship", None), ensure_ascii=False, sort_keys=True
        )
        await self.star.on_message(self._sim("一大段不是用户说的话"))
        await asyncio.sleep(0.02)
        after = dict(self.core.mood.profile(uid) or {})
        self.assertEqual(after.get("turn_count"), before.get("turn_count"))
        self.assertEqual(
            json.dumps(
                self.core._scope.peek_user(uid, "relationship", None), ensure_ascii=False, sort_keys=True
            ),
            rel_before,
        )

    async def test_inject_context_keeps_expression_but_empties_user_text(self):
        ev = self._sim("【起念背景】用户明天上午十点要开会")
        req = FakeProviderRequest()
        calls = {}
        self.core.build_injection = lambda uid, **kw: calls.setdefault("text", kw.get("text")) or ""
        self.core.schedule.note_today_plans = lambda text: calls.setdefault("plans", []).append(text)
        await self.star.inject_context(ev, req)
        self.assertIn("本轮主动表达参考", injected_text(req))
        self.assertEqual(calls.get("text"), "")
        self.assertFalse(calls.get("plans"))

    async def test_simulated_reply_only_recorded_after_send_confirmed(self):
        ev = self._sim("模拟触发")
        ev.set_extra("_hcore_turn_id", "turn-sim-market")
        result = type("R", (), {"get_plain_text": lambda self: "我到家啦"})()
        ev.get_result = lambda: result
        calls = []
        self.core.note_her_words = lambda *a, **k: calls.append(("words", a, k))
        self.core.mood.note_spoke = lambda *a, **k: calls.append(("spoke", a, k))
        self.core.mood.readable = lambda *a, **k: True
        self.core.psyche_note_turn = lambda *a, **k: calls.append(("psyche", a, k))
        self.core.self_note_turn = lambda *a, **k: calls.append(("self", a, k))
        self.core.mind.observe_outbound = lambda *a, **k: calls.append(("mind", a, k))
        self.core.mind.release_turn = lambda *a, **k: None
        response = type(
            "Resp",
            (),
            {
                "text": "我到家啦",
                "result_content_type": type("CT", (), {"name": "LLM_RESULT"})(),
                "get_plain_text": lambda self: "我到家啦",
            },
        )()
        await self.star.note_her_reply(ev, response)
        self.assertFalse([c for c in calls if c[0] in ("words", "spoke")])
        ev._has_send_oper = False
        await self.star.note_mind_sent(ev)
        self.assertFalse([c for c in calls if c[0] in ("words", "spoke")])
        ev._has_send_oper = True
        await self.star.note_mind_sent(ev)
        self.assertIn("words", [c[0] for c in calls])
        self.assertIn("spoke", [c[0] for c in calls])


if __name__ == "__main__":
    unittest.main()
