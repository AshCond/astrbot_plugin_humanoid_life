# 更新日志

<!--
【给后续改这个仓库的 AI 看：渲染后用户看不到这段】

每个版本的每条记录都必须让读者能从用户可见结果追溯到变更原因和设计取舍；新增功能也要写清需求，不用空泛的「增强沉浸感」「提高智能度」代替证据。
- 一条只写一个可独立理解的行为变化，按「改动；原因：复现条件下的根因或明确需求；理由：为什么该方案能解决问题，以及刻意保留/限制了什么边界」组织。不要把无关模块、版本同步、打包过程或用户原话塞成一条。
- 修复项写清旧行为何时发生、修复后有什么可观察差异；新增项写清触发入口、作用范围和默认行为；删除/收紧项写清被移除的行为及其影响对象。涉及配置时列出键名、默认值/范围和旧配置升级行为；涉及数据格式、身体/情绪状态、隐私隔离、权限或跨插件接口时，写清数据来源、兼容/失败边界，不宣称未验证的能力。
- 测试写在该版本独立的「测试」小节，记录实际运行的完整测试集及 RAN / FAIL / ERR；没跑的部分明确写出，不虚报通过。测试结果不写进功能条目。
- 不写与本次更新无关的文字：不写版本对齐/同步发版说明、过程复盘或「本次整理 / 清理」等元信息。
- README 与 metadata.yaml 的功能描述不写版本号（版本徽章、升级说明、更新节奏示例除外）；功能项不超过 20 字。只改与本次变更直接相关的文档段落。
-->

> 💬 各位朋友如果在使用中觉得哪方面有问题，欢迎直接在[仓库 Issues](https://github.com/AshCond/astrbot_plugin_humanoid_core/issues)提问反馈——有反馈才能有提升~
>
> ⚠️ 每次更新都有可能带来默认值变化，更新后请留意一下配置项~

## v4.5.10 — 辅助调用独立计费与情绪预算前置拦截（2026-12-30）

- **用户可观察**：预算用完后，情绪分析不再每隔几条消息尝试一次，也不会再刷「情绪分析失败：已被节流跳过」「情绪分析未返回结果」警告；心理记录、自我反思、角色素材各自独立计费，不再占用日程保留额；预算挡回日程时，用户来访标记不会被吞掉，预算恢复后仍能触发一次重排。
- **改动**：`humanoid/llm.py` 新增 `PURPOSE_PSYCHE="心理记录"`、`PURPOSE_SELF="自我反思"`、`PURPOSE_ROLE_MATERIALS="角色素材"`，并入 `GATE_EXEMPT_PURPOSES`（绕开空闲/最小间隔，但仍占每日预算并受保留额约束）。`humanoid/psyche.py`、`humanoid/self_model.py` 改用各自用途；`humanoid/services/schedule.py` 的角色素材改用 `PURPOSE_ROLE_MATERIALS`，`_due` 先检查闸门再消费来访标记。`humanoid/services/mood.py` 调模型前先查预算，预算不足时跳过并每天每角色记一次拦截日志；`情绪分析未返回结果` 警告改为 5 分钟节流；调用带 `role_label`。
- **原因**：线上 23:32、23:37、23:49 的日志显示预算耗尽后情绪分析仍按消息间隔反复尝试并刷警告；心理记录、自我反思、角色素材原来都挂在「日程生成」用途，既挤占日程额度，也让诊断里的日程调用数失真；`_due` 在闸门拒绝前就消费来访标记，预算耗尽时用户消息触发的重排会被丢掉。
- **理由**：辅助调用独立计费后，日程保留额只留给日程，诊断也能看出每个用途的实际消耗；预算拦截前置到调用前，既省掉无效尝试，也避免失败警告刷屏；来访标记只在真正可生成时消费，预算恢复后不会丢事件。
- **版本**：4.5.9 → 4.5.10。
- **测试**：完整 `pytest tests -q -p no:randomly` —— **RAN 3293 / PASS 3292 / FAIL 0 / ERR 0 / skipped 1（5463 subtests passed，155.06 秒）**；新增 `tests/test_services.py::MoodTest::test_budget_exhausted_skips_mood_before_provider`、`tests/test_v458_budget_schedule_guard.py::BudgetBackoffTest` 的用途/来访用例，更新 `test_psyche.py`、`test_self_layer.py` 的用途断言。

## v4.5.9 — 补充过滤单句回复原话（2026-12-30）

- **用户可观察**：角色回复不再复述上一轮自己的句子；「〔我最近经历的〕」块只保留真正发生过的事件，不再出现带「她：」「我：」「他：」前缀的回复原文。
- **改动**：`humanoid/prompt_blocks.py` 的 `_is_chat_transcript` 在整轮「他：…／她：…」之外，同时过滤单句「她：…」「我：…」「他：…」回复原话；`episode_block` 读取时跳过这些条目。`self_note_turn` 仍只写层 A 供自我反思，但不再进入聊天提示词的「最近经历的」块。
- **原因**：v4.5.8 只过滤了整轮「他：…／她：…」条目；线上层 A 会把不含第二人称的回复存成「她：<回复原文>」，仍被 `episode_block` 注入，模型继续照着上一轮复述。
- **理由**：带说话人前缀的条目是上一轮对话/回复的副本，不是「经历」；在注入边界统一过滤，旧数据无需删除，也不会再成为复述素材。真正发生过的事件（如「下午出门买了菜」）不受影响。
- **版本**：4.5.8 → 4.5.9。
- **测试**：完整 `pytest tests -q -p no:randomly` —— **RAN 3290 / PASS 3289 / FAIL 0 / ERR 0 / skipped 1（5463 subtests passed，162.76 秒）**；更新 `tests/test_v458_no_repeat_injection.py`。

## v4.5.8 — 日程预算硬上限与重复回复修复（2026-12-30）

- **用户可观察**：每日模型调用额度用完后，日程生成不再每 30 秒重试，也不再每 5 分钟刷「今日预算已用完」；预算耗尽后退避到次日零点，当天由本地兜底段接上时间线。日程保留额改为从总额度里划出，其他用途用到 `budget - reserve` 就停，总调用量不会再越过 `llm_daily_call_budget`。角色回复不再复述上一轮对话或自己的上一句：用户消息里不再出现带上一轮回复原文的「〔我最近经历的〕」和「你最近说过」块。
- **改动**：`humanoid/llm.py` 的 `_budget_verdict` 改为总预算硬上限，非日程用途在 `budget - reserve` 处返回新原因 `reserve`；`_schedule_reserve` 夹到 `budget - 1`；新增 `seconds_until_reset()`；预算类 `log_block` 每个用途+角色每天只记一次；`LLMResult` 带 `gate_reason`。`humanoid/services/schedule.py` 的 `_due` 按当前段记录困意已处理（`schedule_pressure_handled`），同一段只触发一次，并在该分支检查闸门；`ensure_fresh` 调模型前先查闸门，预算拒绝设退避到次日零点且不消费待处理事件；`ensure_role_materials` 预算拒绝时不再投递。`humanoid/core_instance.py` 的 `self_note_turn` 不再把「他：…／她：…」整轮原话写进经历；`humanoid/prompt_blocks.py` 的 `episode_block` 过滤旧版整轮原话条目；`humanoid/style_learning.py` 的 `inject_block` 只提醒别复读、不再列出上一轮回复原文；诊断文案与配置注释同步。
- **原因**：线上 `llm_usage.json` 显示 2026-12-30 已用 300/300（日程 290、情绪 10）。旧 `_budget_verdict` 在总额度用完后仍允许日程使用保留额，总调用量可以越过预算；旧 `_due` 在困意越线时每个 30 秒 tick 都返回 True，模型排了醒着的段就反复生成，直到烧光额度；预算挡回不设退避，后台持续重试并刷日志。重复回复方面，会话记录里用户消息被注入的「〔我最近经历的〕」直接包含上一轮「他：…／她：…」原话，`style.inject_block` 也列出最近 3 条回复原文，模型照着这些句子复述。
- **理由**：保留额只有从总预算内划出才能真正保护日程又不越过上限；困意触发按当前段去重，既保留「困到该换段」的能力，又不会在同一段内反复生成；预算耗尽退避到次日零点符合额度按自然日重置的语义。整轮对话原话属于会话历史，不属于「经历」；把它从经历注入与回复避重块里移除，模型就没有可复述的上一轮原文，同时保留只关于她自己的经历与「别复读」提醒。
- **版本**：4.5.7 → 4.5.8。
- **测试**：完整 `pytest tests -q -p no:randomly` —— **RAN 3290 / PASS 3289 / FAIL 0 / ERR 0 / skipped 1（5463 subtests passed，169.22 秒）**；新增 `tests/test_v458_budget_schedule_guard.py`、`tests/test_v458_no_repeat_injection.py`；重写 `tests/test_v3132_budget_reserve.py`；更新 `test_v510_jargon_style.py`、`test_v457_role_file_isolation.py`。

## v4.5.7 — 角色表达数据文件隔离（2026-12-30）

- **用户可观察**：不同角色（如「阿莉娜」与「娜莉灵」、「露娜」与「茉心」）不再共用同一份表达偏好、最近回复和群黑话文件；一个角色不会再读到另一个角色的「你最近说过」样例或黑话释义。旧的共享文件不再被读取，每个角色从自己的新文件开始记录。
- **改动**：`humanoid/style_learning.py` 与 `humanoid/jargon.py` 的 `StyleStore`/`JargonStore` 文件名改为「清洗后的可读前缀 + 原始 `role_id` 的 sha256 前 16 位」，新文件写入 `role_id` 并在读取时校验；新增 `humanoid/role_files.py` 统一文件名与旧文件归属判断；仅当旧文件名由未经清洗的 `role_id` 原样拼成（例如纯数字 QQ 号）时才把旧数据迁移到新路径，`persona-id:中文` 这类旧共享文件不再读取；`tests/test_v457_role_file_isolation.py` 新增 7 条。
- **原因**：旧 `_safe_name` 把 `role_id` 中所有非 `[A-Za-z0-9_.-]` 的字符替换成 `_`，`persona-id:阿莉娜` 与 `persona-id:娜莉灵` 都生成 `persona-id____`，`persona-id:露娜` 与 `persona-id:茉心` 都生成 `persona-id___`，两组角色分别共用 `style_*.json` 和 `jargon_*.json`。共享文件里 `replies[user_id]` 混着两个角色的回复，`inject_block()` 又把最后 3 条拼成「你最近说过」塞进系统提示，角色便照着另一个角色的腔调继续写，污染越滚越大。
- **理由**：文件名直接包含原始 `role_id` 的哈希，任何两个不同 `role_id` 都不会再落到同一个文件；文件内记录 `role_id` 并在读取时校验，后续即使文件被手工复制也不会串读。旧文件迁移只接受未经有损清洗的 `role_id`，因为中文 persona 的旧共享文件无法可靠拆回各角色，宁可让它们从干净的新文件开始，也不把已经混入的内容读回来；已有 `state.json`、experience 与 psyche 里记录下来的旧回复不做清洗。
- **版本**：4.5.6 → 4.5.7。
- **测试**：完整 `pytest tests -q -p no:randomly` —— **RAN 3280 / PASS 3279 / FAIL 0 / ERR 0 / skipped 1（5463 subtests passed，260.71 秒）**；新增 `tests/test_v457_role_file_isolation.py` 7 条。
- **Logo 升级（同版本）**：`logo.png` 替换为新的绿发猫耳角色图标（雪花背景，510×510）；版本保持 4.5.7 不变，功能代码未改。
- **验证**：仅替换图标与更新记录；完整 `pytest tests -q -p no:randomly` 通过（RAN 3280 / PASS 3279 / FAIL 0 / ERR 0 / skipped 1，5463 subtests passed）。

## v4.5.6 — 低好感态度表达（2026-12-28）

- **用户可观察**：好感掉到 20 以下（例如 5）时，情绪注入会明确给出「厌恶/不想让你靠近」，心情标签改为厌恶/反感且不再追加「自然/平常心」；即使心智层同时有「欣喜/期待」，低好感态度也不会被盖掉。
- **改动**：`humanoid/emotion.py` 新增 `absolute_attitude()`，`_attitude()` 在好感 <20 时优先返回负面态度；`humanoid/prompt_builder.py` 在情绪注入里用低好感态度覆盖心智层情绪，同时保留「心智层没有新情绪时不凭空补普通候选」的旧行为；`humanoid/data/mood_map.py` 低好感标签改为厌恶/反感且不再追加自然/平常心；`tests/test_v456_affection_attitude.py` 新增 2 条。
- **原因**：旧 `_attitude()` 只比较 `affection - base_affection`，好感被设到 5 时基线也变 5，差值 0，情绪层什么都不说；心情标签在低好感时仍补「自然/平常心」，看起来像什么都没发生。
- **理由**：只改低好感（<20）的表达，不恢复关系门槛、不改 CCB/亲密判定；心智层空结果时不补普通候选，避免普通场景凭空多一句情绪。
- **边界**：市场版不包含 CCB/意愿模块；不改变好感衰减/涨幅、情绪判定与安全闸；不引入硬拉黑。
- **版本**：4.5.5 → 4.5.6。
- **测试**：完整 `pytest tests -q -p no:randomly` —— **RAN 3273 / PASS 3272 / FAIL 0 / ERR 0 / skipped 1（5463 subtests passed，206.76 秒）**；新增 `tests/test_v456_affection_attitude.py` 2 条。

## v4.5.5 — 群聊多人上下文与主动接话（2026-12-28）

- **用户可观察**：群聊里每条消息会明确标出发送者，当前说话的人只是其中一位，不再把不同人的话合并成同一个人；主动社交决定插话并唤醒正常回复链路时，她会知道这次是主动接话、不是被点名，用短句接当前话题，不写成客服回复。
- **改动**：`humanoid/prompt_builder.py` 的群聊场景句新增多人发送者约束；`main.py` 识别主动社交的 `_aso_group_air` 标记并注入主动接话提示；`tests/test_v455_group_air.py` 新增 3 条。
- **原因**：AstrBot 自带群上下文和 Who Is Who 只补了部分发送者标签；市场版的群聊提示原来只说明“还有别人”，主模型仍可能把多条消息当成同一个人；主动接话被唤醒时没有标记，模型会当成普通群消息。
- **理由**：只在群聊注入里补“谁在说”和“这次是主动接话”，不改情绪/亲密判定；主动接话仍走正常回复链路；不把群成员批量建档（`mood_enabled_in_group` 仍默认关）。
- **边界**：不动安全闸、关系阶段与主动社交的发送时机；市场版不包含 CCB/亲密模块；不做多消息连发；Who Is Who 保持现状。
- **版本**：4.5.4 → 4.5.5。
- **测试**：完整 `pytest tests -q -p no:randomly` —— **RAN 3271 / PASS 3270 / FAIL 0 / ERR 0 / skipped 1（5463 subtests passed，153.23 秒）**；新增 `tests/test_v455_group_air.py` 3 条，同步更新群聊注入金标。

## v4.5.4 — 情绪表达与主动消息联动（2026-12-28）

- **用户可观察**：情绪注入从只给主导一条，变成主导 + 夹杂 + 微带三层（夹杂需超过主导强度的 30%），并按主导情绪附一句语气倾向；好感 100 时也能出现撒娇、厌烦、无聊，心情标签不再因高好感固定写「开心」；关系画像面板新增关系趋势、正面互动占比、互动频率；主动社交 v5.5.2+ 会读取 `brief.emotion`，按她自己的情绪生成主动消息。
- **改动**：`humanoid/mind/emotions.py` 新增 `TONE_HINTS`、`tone_hint()`、`layers()` 与只读 `peek_*`；`summary()` 输出三层与语气；`humanoid/mind/runtime.py` 新增 `emotion_state()`；`humanoid/emotion.py` 的 `_extra_moods()` 增加不依赖好感涨幅的撒娇/无聊/厌烦候选；`humanoid/data/mood_map.py` 的 `generate_mood_tag()` 按精力、亲近欲、攻击性生成「撒娇/厌烦/无聊」等状态；`humanoid/api.py` 的 `brief()` 新增 `emotion` 块；`humanoid/services/relationships.py` 的 `affect` 增加 `positive`、`last_interaction` 与 `panel_payload()["derived"]`；`views/panel/index.html` 展示三项派生指标。
- **原因**：参考 emotionai 的表达层，旧版只注入 top-1（后改 top-2），有情绪词没有语气方向；高好感时心情标签固定偏「开心」，`_extra_moods` 的撒娇/负向维度又依赖好感涨幅，导致好感封顶后情绪单一；主动消息拿不到她自己的情绪，还把 `mood_tag` 误写成 TA 的状态。
- **理由**：只改表达与展示，不引入 emotionai 的 `<thought>`、伪造消息或纯 LLM 自报；阈值 0.3 沿用其口径；数据仍用 PAD/本体/衰减/三道闸；高好感只保留关系底色，不再压掉撒娇/厌烦/无聊；门面走只读 `peek_*`，不消费、不建条目；旧档案缺 `positive` 不猜值，显示 —。
- **边界**：不改情绪判定、衰减、好感/冷静期、关系阶段与安全闸；不引入硬拉黑；群聊仍按原逻辑；面板不建档（peek mood）；主动消息情绪块缺省时旧版社交层按原逻辑工作；不包含 CCB/亲密模块。
- **版本**：4.5.3 → 4.5.4。
- **测试**：完整 `pytest tests -q -p no:randomly` —— **RAN 3268 / PASS 3267 / FAIL 0 / ERR 0 / skipped 1（5463 subtests passed，153.01 秒）**；新增 `tests/test_v454_emotion_expression.py` 11 条，`test_v300_runtime.py` 补 1 条。

## v4.5.3 — 人格周期与身体种子按 persona id 错开（2026-12-26）

- **用户可观察**：同一设备上的多个人格角色不再共用同一条周期与身体曲线；市场版仍不包含 CCB/亲密场景，只同步不涉及 CCB 的修复。
- **改动**：`humanoid/state.py` 增加 `persona_seed_key()`，`seed_cycle_day()` 接受 persona 键并给存量人格角色做一次 v3 周期重播；`core_instance.py` 传 persona 键；`role_scope.py` 增加 `persona_id`；`services/soma.py` 用 persona id 初始化随机源，并新增身体初值 v2 重播。
- **原因**：旧版周期只按日期、身体随机源不区分人格，同设备多个 bot 会高度相似；用户要求只按人格 id 识别。
- **理由**：persona id 是跨 bot 稳定身份，用它做种子既能让同设备不同人格分开，也能在换 bot 后保持同一人格的连续性；非人格角色回退 role_id 兼容旧数据。
- **边界**：不新增任何 CCB/亲密模块；不改变市场版既有的日程、情绪、群聊与安全逻辑。
- **版本**：4.5.2 → 4.5.3。
- **测试**：完整 `pytest tests -q -p no:randomly` —— **RAN 3255 / PASS 3255 / FAIL 0 / ERR 0 / skipped 1（159.52 秒，5459 subtests）**。

## v4.5.2 — 模拟触发不再进入真实用户账本（2026-12-21）

- **用户可观察**：主动社交注入的模拟用户消息不再被当成真实用户发言，不推进时间、关系、情绪与消息计数；请求侧也不再把模拟正文当成用户原话解析。模拟轮次里她真正说出口的话只在宿主确认发送成功后记账。
- **改动**：`main.py` 的 `on_message()` 跳过带 `_aso_simulated` 的事件；`inject_context()` 对模拟事件把 `said` 置空并跳过 `note_today_plans`；`note_her_reply()` / `capture_reply_on_send()` 对模拟事件延后到 `note_mind_sent()`，在 `_has_send_oper` 为真后记录她的话、情绪发言与心理/自我反思。
- **原因**：与 Pro 版相同，ASC 的模拟消息会走正常消息链路，旧版 `on_message()` 没有来源排除，导致虚构处境文本改动真实关系与情绪账。
- **理由**：只按事件来源隔离入站与请求侧文本解析，仍在 `on_llm_request` 注入状态与 ASO 表达背景；出站记账绑定宿主发送确认，避免生成成功但发送失败被记成发生过。市场版没有旧生成器路径，因此不引入 Pro 的新关系字段。
- **边界**：不改普通消息的入站与出站记账；不改配置项；不改变模拟/legacy 选择条件；不写 ASC 状态文件。
- **版本**：4.5.0 → 4.5.2。
- **测试**：完整 `pytest tests -q` —— **RAN 3255 / PASS 3255 / FAIL 0 / ERR 0 / skipped 1（201.09 秒）**。新增 `tests/test_v452_simulated_isolation.py` 3 条覆盖模拟入站隔离、请求侧文本清空与副作用跳过、模拟出站确认后记账；版本断言同步为 4.5.1。

## v4.5.0 — 去掉内置记忆，表达页可编辑（2026-12-19）

- **用户可观察**：不再读取或注入长期记忆，也不摘录、回放用户原话；面板「记忆」页签换成「表达」页，可新增、修改、删除群黑话及含义，也可新增、修改、采用、撤回表达偏好；黑话每日预算触发时只写调试日志，不再刷屏。
- **改动**：删除 `humanoid/recall.py` 与内置原话摘录、`memory_text` 提示词链路、`master_aware` 的记忆读取与写入、`master_memory_enable` 配置（schema 175 → 174）；`memory_link` 只保留向记忆插件 `record_external_memory` 的写回（默认 8 秒、上限 10 秒），按返回字典判定成功；面板新增表达页及增删改接口；`jargon.py` / `style_learning.py` 增加面板维护能力；清理旧状态机的模块、配置、命令、文案与历史文档残留。
- **原因**：内置记忆与专门记忆插件职责重叠，每轮拼接记忆文本会重复注入；市场版与 Pro 版的面板和功能出现分叉。
- **理由**：记忆的检索、注入与生命周期交给记忆插件，本插件只在生活事件结束时幂等写回；黑话与表达偏好的内容由用户在面板里可见地维护，不再藏在开关背后。
- **边界**：旧 `state.json` 中的历史原话键不再读取也不迁移；配置删除了 `master_memory_enable`，旧配置里该键被忽略；记忆写回失败只进诊断，不阻塞回复；市场版与 Pro 版共用 `plugin_data/humanoid_core/`，二选一启用；旧状态机相关指令、配置与状态键不再读写。
- **测试**：完整 `pytest tests -q` —— RAN 3253 / PASS 3252 / FAIL 0 / ERR 0 / skipped 1 / subtests 5459 passed（156.19 秒）。

## v4.4.0 — 同步动态心智运行时并精简模块（2026-12-18）

- 面板是一整块列表，不做分组；144 项里 94 项跟着各自的主开关显隐。

- **用户可观察**：普通聊天不再每轮注入「TA 隔了 4 小时没吭声」这类秒表句；同一话题说过一次不再反复带回。新增「你此刻的状态」块，只在情绪变化或未表达事件时出现。面板移除了三组不再使用的卡片与两条数值轴，命令表精简一条。
- **改动**：同步 Pro 的动态心智运行时（humanoid/mind/ 与 injection_orchestrator.py），on_message 与真实发送钩子接入事件生命周期；关闭开关 mind_runtime_enabled 退回旧行为。同步了群黑话词库与表达偏好学习两项辅助模块（jargon.py / style_learning.py，共 22 个配置键与两条管理指令，均为本地学习、不额外调用模型）。移除三个不再使用的模块及其配置键、状态键、命令、面板卡片与提示词文案。
- **原因**：市场版与 Pro 版能力分叉，旧注入每轮重拼间隔、事件被误消费、情绪靠静态查表；同时旧版本保留了一批已停用模块的实现与入口，需要彻底收敛，避免继续暴露在配置和面板里。
- **理由**：心智运行时把时间降为参数、事件按 turn 事务提交、情绪按评价与时间演化，从结构上消除复读；模块收敛从代码、配置、提示词到面板和文档一次性完成，不做只改文案的委婉保留。
- **边界**：不迁移旧状态；已移除模块的旧键留在历史存档中但不再读写，配置里保留亲近感（libido）与唤醒度（arousal）作为一般情绪/身体轴。认主等 20 项非相关配置保留。旧配置文件里已删的键被忽略，默认值按新代码生效。
- **测试**：完整 pytest tests -q —— RAN 3268 / PASS 3267 / FAIL 0 / ERR 0 / skipped 1 / subtests 5475 passed（约 187 秒）。
