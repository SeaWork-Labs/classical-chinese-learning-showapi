---
name: classical-chinese-learning-showapi
description: 输入文言文全文（≤300字），自动完成合规检查与注解拼音深度清洗，一键生成古典意境配图、TTS纯净朗读音频、教学级白话翻译及实词/虚词/特殊词/句式深度解析；适用于文言文教学备课、古文自学、课件配图、诵读音频制作等教育场景
dependency:
  python: []
---

# 文言文沉浸式学习

## 任务目标
- 输入文言文全文（限300字内），一键交付“意境配图 + TTS朗读音频 + 教学级翻译解析”多模态学习内容
- 具备合规与字数阻断检查、文本深度清洗、意境配图生成、纯净TTS朗读、白话翻译、字词句式深度解析能力
- 触发场景：文言文备课、古文自学、课件配图、诵读音频制作、字词句式教学

## 能力组成

### 能力流程描述
本技能由 8 个步骤构成一条“清洗 → 三路并行 → 聚合交付”的处理链路：

1. **输入合规与字数阻断检查**：接收用户输入的文言文全文原始内容（≤300字，可含注解符号与拼音标注），进行内容合规与字数校验；违规或超限输入直接阻断（is_valid=false）并返回结论文字，避免无效消耗。
2. **文本深度清洗**：对合规文本剥离注解符号、拼音标注、冗余符号，产出“纯净文言文全文”（cleaned_text），作为后续所有任务的统一文本源。
3. **三路并行处理**（均以 cleaned_text 为输入）：
   - **配图链路**：先提取文言文意境并构建配图提示词 → 启动古典风格意境配图生成任务（含中文文本元素，比例支持 1:1、16:9、4:3、3:4、9:16）→ 轮询生成状态直至成功（最长600秒、间隔5秒）；
   - **音频链路**：调用 glm-tts 模型启动 TTS 纯净朗读任务（无杂音人声朗读）→ 轮询音频生成状态直至成功（最长600秒、间隔5秒）；
   - **解析链路**：生成教学级白话翻译、实词/虚词/特殊词辨析、判断句/被动句/倒装句等句式特征分析，并提炼核心主题。
4. **结果聚合输出**：将合规结论、纯净文本、配图URL、音频URL、翻译、字词解析、句式分析、核心主题聚合为一份结构化 JSON 结果一次性返回。

数据流转方式：original_text 经“合规检查 → 深度清洗”形成 cleaned_text 后，同时分发至配图、音频、解析三条链路；配图与音频链路内部各自包含“启动任务 → 轮询状态”两段异步子流程；人机协作节点主要为入口处的输入提供与合规阻断时的反馈修正。

### 技能能力组成流程图
官方流程图：

![文言文沉浸式学习工作流流程图](https://oss.showapi.com/workflow/6a13a91c9e64f2c7637a7564/6a47359d3c51f26f0e007d3c/snapshot/flow_chart/c8326ea320.jpg?t=1783303508)

文本可渲染流程图（Mermaid）：

```mermaid
flowchart TD
    A["用户输入<br/>original_text（≤300字）+ aspect_ratio"] --> B["① 输入合规与字数阻断检查"]
    B -- "is_valid=false（违规/超限）" --> Z["返回合规结论 compliance_result<br/>流程阻断终止"]
    B -- "is_valid=true" --> C["② 文本深度清洗<br/>剥离注解/拼音/冗余符号 → cleaned_text"]
    C --> D["③ 意境提取与配图提示词构建"]
    C --> F["⑥ 启动TTS纯净朗读（glm-tts）"]
    C --> H["⑧ 教学级翻译与深度解析"]
    D --> E["④ 启动古典意境配图生成"]
    E --> G["⑤ 轮询配图生成状态（≤600s，间隔5s）"]
    F --> I["⑦ 轮询TTS音频生成状态（≤600s，间隔5s）"]
    G --> P["聚合输出 image_url"]
    I --> Q["聚合输出 audio_url"]
    H --> O["聚合输出 translation / word_analysis /<br/>syntax_analysis / core_theme"]
    P --> R["最终交付多模态学习内容"]
    Q --> R
    O --> R
```

## 前置准备
- 凭证：配置 ShowAPI AppKey，凭证名称：showapi_appkey
- **鉴权配置**：
  本 Skill 调用需要 AppKey 鉴权。所有 API 请求的 URL 查询参数中需携带 `appKey={你的AppKey}`。

  ### 如何获取 AppKey
  如果你还没有 AppKey，请按以下步骤通过手机验证获取：
  1. 请用户提供手机号（中国大陆手机号）
  2. 调用发送验证码接口：
     ```
     POST https://www.showapi.com/auth/agent_sendCode
     Content-Type: application/x-www-form-urlencoded

     phone={手机号}
     ```
     成功响应：`{"flag":true,"remark":"发送成功"}`
  3. 请用户查看手机收到的6位验证码并告诉你
  4. 调用验证接口获取 AppKey：
     ```
     POST https://www.showapi.com/auth/agent_verify
     Content-Type: application/x-www-form-urlencoded

     phone={手机号}&code={验证码}
     ```
     成功响应：`{"flag":true,"app_key":"你的AppKey"}`
  5. 将获取到的 app_key 保存，后续所有 API 调用 URL 中携带 `appKey={app_key}` 参数

  ### 注意事项
  - 验证码5分钟有效，每分钟只能发送1次
  - 如果手机号已注册过易源数据平台账户，会直接返回该账户的 AppKey，不会重复注册
  - AppKey 获取后请妥善保存，避免重复验证
  - 代码中优先通过环境变量 `SHOWAPI_APP_KEY` 读取 AppKey，未设置时脚本会交互式提示输入
- 模拟体验：无 appKey 时，系统自动触发模拟调用，直接返回完整结果，快速预览生成效果
- 依赖：仅使用 Python 标准库，无需安装第三方包

## 操作步骤
### 模拟体验流程（无 appKey）
1. **自动触发模拟调用**
   系统检测到未配置 appKey 时，自动向 `https://www.showapi.com/_nuxt3/api/2405-105` 发送 POST 请求（body: `{"flow_id":"6a47359d3c51f26f0e007d3c"}`），直接获取完整模拟生成结果。**此过程为一次性返回，不执行 execute_task.py 和 query_task.py。**

2. **可视化预览**
   将返回的 JSON 结果以 HTML 形式可视化展示，重点呈现配图（图片）与朗读音频。

3. **引导真实调用**
   提示用户当前为无 appKey 的模拟运行结果。如需真实调用，请通过手机验证获取 AppKey（步骤见「前置准备-鉴权配置」），并在后续所有 API 调用 URL 中携带 `appKey={app_key}` 参数。

### 标准流程（有 appKey，同步执行）
1. **收集用户输入**
   获取用户提供的文言文全文（必填，限300字以内，允许包含注解符号与拼音标注，工作流会自动清洗），并确认配图比例（选填，默认 1:1）。

2. **入参校验与清洗（推荐先执行）**
   使用校验脚本对入参进行非空、300字上限、比例取值校验，并完成空白符/零宽字符等数据清洗与参数格式化，避免无效请求造成消耗：
   ```bash
   python scripts/query_task.py --original-text "有两虎争人而斗者，管庄子将刺之。……" --aspect-ratio 3:4
   ```
   返回 `is_valid=true` 及清洗后的参数，再执行下一步；若 `is_valid=false`，根据 `errors` 提示修正输入。

3. **提交执行任务（同步等待完整结果）**
   ```bash
   python scripts/execute_task.py --original-text "有两虎争人而斗者，管庄子将刺之。……" --aspect-ratio 3:4
   ```
   配图与音频生成耗时较长（工作流内部轮询超时600秒），脚本将阻塞等待直至返回聚合结果。

4. **等待结果完成**
   必须等待脚本返回完整 JSON 结果，禁止中途截断。

5. **结果解析与落地应用**
   - `is_valid=false`：仅关注 `compliance_result`，提示用户修正输入（删减字数或调整内容）后重试；
   - `is_valid=true`：依次提取 `cleaned_text`、`image_url`、`audio_url`、`translation`、`word_analysis`、`syntax_analysis`、`core_theme`。

6. **生成html页面**
   生成一个简单的html页面融合返回的主要信息，特别是配图（`<img>` 嵌入 image_url）与朗读音频（`<audio>` 嵌入 audio_url），并将翻译、字词解析、句式分析以教学卡片形式排版呈现。

## 使用示例
### 示例1：文言文课文备课（教师场景）
- 输入：《管庄子刺虎》全文（约90字）+ 配图比例 3:4
- 流程：query_task 校验入参 → execute_task 提交执行 → 等待完整结果
- 产出：纯净课文文本、竖版古典意境配图、TTS朗读音频、白话翻译、实词/虚词/特殊词解析、判断句等句式分析、核心主题
- 配置要点：aspect_ratio=3:4 适配课件竖版插图；解析结果可直接生成教案素材

### 示例2：带注解古文的自学辅助
- 输入：一段含拼音标注与注释符号的文言文影印文字
- 流程：提交执行 → 合规检查通过 → 自动清洗 → 三路并行生成
- 产出：剥离注解拼音后的纯净文本 + 朗读音频 + 教学级解析
- 配置要点：无需手工预处理，原始文本直接输入即可

### 示例3：名句配图与诵读音频制作（内容创作场景）
- 输入：文言文名句 + 配图比例 16:9
- 流程：校验 → 执行 → 解析 → HTML可视化
- 产出：横版古典配图 + 纯净朗读音频，可用于课件、短视频、海报
- 配置要点：aspect_ratio=16:9 适配横版画面；9:16 适配手机端竖屏内容

## 生成效果示例
### 描述
技能运行成功后（is_valid=true），返回一份聚合 JSON，包含九类内容：
- `is_valid` / `compliance_result`：合规检查布尔结果与结论文字说明；
- `cleaned_text`：剥离注解、拼音后的纯净文言文全文（Markdown格式）；
- `image_url`：依据文言文意境生成的古典风格配图（含中文文本元素），可直接嵌入课件或页面；
- `audio_url`：基于纯净文本的 TTS 纯净朗读音频，可直接播放；
- `translation`：流畅的白话文翻译（Markdown格式）；
- `word_analysis`：字词深度解析，分为 `real_words`（实词）、`function_words`（虚词）、`special_words`（特殊词）三组，每组条目含词、释义、词性、用法备注；
- `syntax_analysis`：句式特征分析（`sentence_patterns`），含句式名称、解析说明、文中例句；
- `core_theme`：核心主题与文化内涵提炼。

可视化呈现方式：建议以 HTML 页面聚合展示——顶部放意境配图与音频播放器，下方以卡片呈现翻译、字词表格、句式列表与主题总结。

### 输出案例
> 说明：若输出结果包含图片，**优先插入对应图片资源**，之后再输出 JSON / Markdown 格式的文本内容。

**意境配图与学习内容效果（案例展示）**

![文言文意境配图与学习内容示例1](https://oss.showapi.com/workflow/6a13a91c9e64f2c7637a7564/6a47359d3c51f26f0e007d3c/snapshot/caseImgs/27e3042c76.png?t=1783055679)

![文言文意境配图与学习内容示例2](https://oss.showapi.com/workflow/6a13a91c9e64f2c7637a7564/6a47359d3c51f26f0e007d3c/snapshot/caseImgs/01450552fa.png?t=1783055680)

![文言文意境配图与学习内容示例3](https://oss.showapi.com/workflow/6a13a91c9e64f2c7637a7564/6a47359d3c51f26f0e007d3c/snapshot/caseImgs/268bbaa681.png?t=1783055681)

**接口返回 JSON 实际形态（以《管庄子刺虎》为例，节选）：**

```json
{
  "showapi_res_body": {
    "is_valid": true,
    "compliance_result": "输入通过合规与字数检查：内容无违规信息，字数在300字上限内",
    "cleaned_text": "有两虎争人而斗者，管庄子将刺之。管与止之曰：“虎者，戾虫；人者，甘饵也。今两虎争人而斗，小者必死，大存必伤。子待伤虎而刺之，则是一举而兼两虎也。无刺一虎之劳，而有刺两虎之名。”",
    "image_url": "https://oss.showapi.com/.../classical_scene_1x1.png",
    "audio_url": "https://oss.showapi.com/.../classical_tts.mp3",
    "translation": "两只老虎为争夺一个人而搏斗，管庄子准备刺杀它们。管与止住他说：“老虎是凶猛的野兽，人是它们的美味诱饵。如今两只虎为争人相斗，小的必定死去，大的必定受伤。你等着去刺杀那只受伤的老虎，便是一次行动而同时获得两只老虎。不用付出刺杀一只老虎的辛劳，却能获得刺杀两只老虎的美名。”",
    "word_analysis": {
      "real_words": [
        {"word": "戾", "meaning": "凶暴、猛烈", "type": "形容词", "note": "“戾虫”指凶猛残暴的动物，此处代指老虎"},
        {"word": "兼", "meaning": "同时占有、兼得", "type": "动词", "note": "“一举而兼两虎”即一次行动兼得两虎"}
      ],
      "function_words": [
        {"word": "者", "meaning": "表提顿，引出判断或说明", "type": "助词", "note": "“虎者，戾虫”中构成判断句标志结构"},
        {"word": "而", "meaning": "表承接、修饰", "type": "连词", "note": "“争人而斗”中连接“争人”与“斗”两个动作"}
      ],
      "special_words": [
        {"word": "甘饵", "meaning": "美味的诱饵", "type": "偏正短语", "note": "以“甘饵”喻人，揭示两虎相斗的根源"}
      ]
    },
    "syntax_analysis": {
      "sentence_patterns": [
        {"pattern": "判断句", "explanation": "采用“……者，……也”的经典判断句式，直接点明事物属性", "example": "虎者，戾虫；人者，甘饵也"},
        {"pattern": "省略句", "explanation": "省略主语，为文言文常见现象，翻译时需补足", "example": "子待伤虎而刺之"}
      ]
    },
    "core_theme": "借“管庄子刺虎”的典故，阐释善于等待时机、利用矛盾、以最小代价获取最大成果的处世智慧"
  },
  "showapi_res_code": 0,
  "showapi_fee_num": 1
}
```

## 资源索引
- [scripts/execute_task.py](scripts/execute_task.py)：调用工作流执行文言文学习内容生成（真实调用时使用）
- [scripts/query_task.py](scripts/query_task.py)：入参校验、数据清洗与参数格式化（真实调用前使用，无网络请求）

## 响应数据结构
### 1. 执行成功响应（is_valid=true 时包含全部产出字段）
```json
{
  "showapi_res_body": {
    "is_valid": true,
    "compliance_result": "合规检查的详细文字说明",
    "cleaned_text": "剥离注解拼音等冗余信息后的纯净文言文全文",
    "image_url": "根据文言文意境生成的古典风格配图URL（含中文文本元素）",
    "audio_url": "基于纯净文本生成的TTS朗读音频URL",
    "translation": "文言文的现代白话文翻译",
    "word_analysis": {
      "real_words": [
        {"word": "实词", "meaning": "释义", "type": "词性", "note": "用法备注"}
      ],
      "function_words": [
        {"word": "虚词", "meaning": "释义", "type": "词性", "note": "用法备注"}
      ],
      "special_words": [
        {"word": "特殊词", "meaning": "释义", "type": "词性", "note": "用法备注"}
      ]
    },
    "syntax_analysis": {
      "sentence_patterns": [
        {"pattern": "句式名称（判断句/被动句/倒装句等）", "explanation": "解析说明", "example": "文中例句"}
      ]
    },
    "core_theme": "文言文核心主题与文化内涵提炼"
  },
  "showapi_res_code": 0,
  "showapi_fee_num": 1
}
```

### 2. 合规阻断响应（is_valid=false 时无后续产出）
```json
{
  "showapi_res_body": {
    "is_valid": false,
    "compliance_result": "输入未通过合规与字数检查的具体原因（如超300字、含违规内容）",
    "cleaned_text": "",
    "image_url": "",
    "audio_url": "",
    "translation": "",
    "word_analysis": {},
    "syntax_analysis": {},
    "core_theme": ""
  },
  "showapi_res_code": 0,
  "showapi_fee_num": 1
}
```

## 注意事项
1. original_text 为必填项，限300字以内；违规或超限输入会被合规检查阻断（is_valid=false），此时不会产出配图、音频与解析内容。
2. aspect_ratio 可选 1:1、16:9、4:3、3:4、9:16，默认 1:1。
3. 配图与 TTS 音频生成耗时较长（工作流内部轮询超时600秒、间隔5秒），脚本网络超时已同步设置为600秒，执行期间请耐心等待完整结果。
4. translation、word_analysis、syntax_analysis、core_theme 等解析内容为 AI 生成，用于教学场景前建议复核关键知识点。
5. 参考费用：约 0.28 元/次（含模型推理价格），以平台实际计费为准。
6. AppKey 通过手机验证获取：验证码5分钟有效、每分钟限发1次；已注册用户将直接返回原有 AppKey。脚本优先读取环境变量 `SHOWAPI_APP_KEY`，未设置时交互式输入。
7. **模拟运行说明**：无 appKey 时系统自动触发模拟调用，一次性返回完整 JSON 结果，不经过 execute_task.py 和 query_task.py，结果仅作效果预览，非真实生成内容。如需真实调用，请通过手机验证获取 AppKey 并配置。