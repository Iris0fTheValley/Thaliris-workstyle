"""Conservative local hints for human review. No I/O or inferred preferences."""

import re
import unicodedata


_SKIP = re.compile(
    r"^\s*[#><{]|```|提示词|以下是|(?:^|\n)(?:user|assistant|system|prompt):"
    r"|如果|假如|要不要|是否|考虑|打算|^计划|(?:不用|别|不要|无需).{0,5}(?:重[做来写]|推翻)|换个方向"
    r"|\b(?:if|maybe|consider|should we|plan to|new direction)\b"
    r"|\b(?:don't|do not|no need to) (?:redo|rewrite|rebuild|scrap|discard)\b"
)
_REDO = re.compile(
    r"(?:全部|整[个套版]|彻底|从头|推倒)(?:重新做|重做|重来|重写|推翻)"
    r"|推倒重来|推翻重做|\b(?:redo|rewrite|rebuild) (?:everything|it all|.{0,40}from scratch)\b"
    r"|\b(?:scrap|discard) (?:this|the whole|everything).{0,35}start over\b"
)
# Distinct process complaints can use different vocabulary for the same issue.
_PROCESS = [
    re.compile(r"不要只停|别再停|不要.{0,8}就结束|你.{0,12}会话结束|你又停|别每次都停"
               r"|you (?:stopped|keep stopping)|don't (?:just )?stop at"),
    re.compile(r"(?:已经|明明|本来就|目前).{0,15}(?:装了|安装|可用|有了|可见).{0,45}(?:还要|别|不要|为什么)"
               r"|(?:别|不要|怎么又|为什么还).{0,30}(?:已经|明明).{0,12}(?:装|有|可用)"
               r"|(?:already (?:installed|available).{0,35}(?:stop|don't|why)|you already have access)"),
    re.compile(r"又问我|别再问|不要反复问|不要每次都问|stop asking me|you keep asking"),
]
_CORRECTION = re.compile(
    r"我说的是|我要的是|我说过|不是让你|你又|还是(?:没|不对|错)|仍然(?:没|不对|错)|又漏了"
    r"|\b(?:you (?:forgot|ignored|missed)|i (?:already told you|asked for|said)|still (?:wrong|missing))\b"
)
_WORDS = re.compile(r"(?=([\u4e00-\u9fff]{2}))|([a-z][a-z0-9_-]{3,})")
_COMMON = set("这个 那个 你的 不是 而是 需要 应该 还是 没有 问题 再次 重新 现在 "
              "this that with from instead again please have need want".split())


def _topic(text):
    for index, pattern in enumerate(_PROCESS):
        if pattern.search(text):
            return {index}
    if _CORRECTION.search(text):
        return {a or b for a, b in _WORDS.findall(_CORRECTION.sub(" ", text)) if "的" not in a} - _COMMON
    return set()


STANDING = re.compile(
    r"(?:以后|今后|长期|始终|默认|每次都|一直都).{0,12}(?:优先|请|使用|用|允许|授权|自行|不要|可以|处理|选择)"
    r"|记入偏好|写入偏好|记住我|我一般喜欢|专门给.{0,12}用的|长期授权"
    r"|\b(?:from now on|in future|by default|standing permission|always prefer|remember my)\b", re.I)


def detect(turns):
    """Group independent corrections within a project. A full redo can stand alone."""
    seen, ids, groups = set(), set(), []
    for turn in turns:
        text = unicodedata.normalize("NFKC", turn["text"]).casefold().strip().replace("’", "'")
        declared = STANDING.search(text)
        if (not declared and not turn["prior"].strip()) or len(text) > 700 or _SKIP.search(text):
            continue
        project, uid = turn["project"], turn["id"]
        key = project, re.sub(r"[\W_]+", "", text)
        if key in seen or uid in ids:
            continue
        seen.add(key)
        ids.add(uid)
        topic = _topic(text)
        redo = bool(_REDO.search(text) or declared)
        if not topic and not redo:
            continue
        for owner, common, members, _ in groups:
            overlap = common & topic
            if owner != project or len(overlap) * 5 < min(len(topic), len(common)):
                continue
            if len(overlap) >= 2 or any(isinstance(w, int) or len(w) >= 5 for w in overlap):
                common.intersection_update(topic)
                members.append(uid)
                break
        else:
            groups.append((project, topic, [uid], redo))
    return [members for _, _, members, redo in groups if redo or len(members) >= 2]
