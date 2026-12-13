#!/usr/bin/env python3
"""
把 WikiShield 的页面脚本（压缩后的 bundle）打补丁，使其适用于 zh.wikipedia.org。

用法：
    python3 patch_wikishield_zh.py 上游bundle.js 输出.js

每条补丁都带"预期出现次数"。上游一更新，只要某条次数对不上，
脚本就会列出来并以非零状态退出（不写输出文件），你就知道哪里要重新处理。

不处理的内容（刻意保留英文）：
  * killswitch 请求（开关页在英文维基）
  * Meta 上的全域封禁 / 全域锁定请求（Meta 本来就是英文）
  * 摘要末尾的 ([[:en:WP:WikiShield|WS]])（跨 wiki 链接照常可用）
  * 界面文字
"""
import re
import sys

# ============================ 需要你填写的配置 ============================

# 你自己的 lang repo 的 raw 前缀，必须以 / 结尾。
# 脚本会在其后拼 <host>/config.json、warnings.js、welcomes.js
LANG_BASE = "https://raw.githubusercontent.com/ZauberViolino/WikiShield-Patch/refs/heads/main/lang/"

HOST = "zh.wikipedia.org"

# 报告页面。以下为我的印象，不保证准确，请在 zhwiki 上逐个核对。
PAGE_AIV = "Wikipedia:当前的破坏"            # 破坏报告（新报告插在第一个 h2 之前）
AIV_HANDLED_MARK = "处理："                   # 举报章节里出现这个词，视为已处理，可再次举报同一用户
PAGE_UAA = "Wikipedia:管理员布告板/不当用户名"  # TODO: 不确定，必须核对
PAGE_RFPP = "Wikipedia:请求保护页面"          # 保护请求（原脚本用的是 /Increase 子页）

# 感谢留言用的模板（不含花括号）。zhwiki 上不确定有没有对应模板。
# 设为 None 则保持英文原样（会在 zhwiki 上发出一个不存在的模板，不建议）。
THANKS_TEMPLATE = None  # 例如 "感谢"（需先确认模板存在且可 subst）

# ================================ 补丁表 ================================

PATCHES = []  # (说明, 旧, 新, 预期次数, 是否正则)


def lit(text):
    """正则替换时，把替换串里的反斜杠按字面量处理。"""
    return text.replace("\\", "\\\\")


def P(desc, old, new, count, regex=False):
    PATCHES.append((desc, old, new, count, regex))

# --- Killswitch 与编辑摘要里的脚本链接 -------------------------------------
KILLSWITCH_PAGE = "User:魔琴/vibe/WikiShield-Patch/Killswitch.json"
SUMMARY_LINK_PAGE = "U:ZbVl/WSP"   # 摘要末尾 (WS) 链接指向的本地页面
# --- 文件头注释（声明 + 魔改说明 + killswitch 页面）---------------------------
HEADER_OLD = (
    r'(?s)\A(\ufeff?\s*)/\*\s*Code is available at https://github\.com/LuniZunie/WikiShield-App'
    r'.*?\*/'
)
HEADER_NEW = (
    "\\g<1>/*\n"
    "NOTICE: This is a MODIFIED version of WikiShield, patched for zh.wikipedia.org.\n"
    "Modified by User:魔琴 (https://github.com/ZauberViolino/WikiShield-Patch).\n"
    "It is NOT the official release; do not report its problems to the original author.\n"
    "\n"
    "Original code is available at https://github.com/LuniZunie/WikiShield-App\n"
    "\n"
    "--------------------\n"
    "INTERFACE ADMINS\n"
    "--------------------\n"
    "\n"
    "This patched version can be disabled via [[%s]]\n"
    "\t> Set WikiShield.disabled to true\n"
    "*/" % KILLSWITCH_PAGE
)
P("文件头注释（声明、魔改说明、killswitch）", HEADER_OLD, HEADER_NEW, 1, regex=True)

P("killswitch 页面", '{_:"User:LuniZunie/JSON/Killswitch.json"}', '{_:"%s"}' % KILLSWITCH_PAGE, 1)
P("killswitch 读取的站点",
  'titles:h._},!1,"en.wikipedia.org")', f'titles:h._}},!1,"{HOST}")', 1)
P("摘要末尾链接（桌面）", '" ([[:en:WP:WikiShield|WS]])"', '"〔[[%s|WS(P)]]〕"' % SUMMARY_LINK_PAGE, 2)
P("摘要末尾链接（移动端）", '" ([[:en:WP:WikiShield#Mobile|WS-Mobile]])"', '"〔[[%s|WS(P)-Mobile]]〕"' % SUMMARY_LINK_PAGE, 2)

# --- 1. 指向你自己的 lang repo ------------------------------------------
P("lang 加载地址",
  "https://raw.githubusercontent.com/LuniZunie/WikiShield-App/refs/heads/main/src/wikishield/lang/",
  LANG_BASE, 3)

# --- 2. 主机名：en -> zh（killswitch 的那处不动）-------------------------
P("warningsLookup 键", 'warningsLookup["en.wikipedia.org"]', f'warningsLookup["{HOST}"]', 14)
P("welcomesLookup 键", 'welcomesLookup["en.wikipedia.org"]', f'welcomesLookup["{HOST}"]', 2)
P("启动时加载 lang 的主机", 'e(["en.wikipedia.org"])', f'e(["{HOST}"])', 1)
P("最近更改（回退）快捷链接",
  "https://en.wikipedia.org/w/index.php?tagfilter=",
  f"https://{HOST}/w/index.php?tagfilter=", 1)

# --- 3. 用户讨论页的月份章节标题：December 2026 -> 2026年12月 -----------
# 这个标题同时用于"本月是否已有章节"和警告历史/等级的判断，所以必须改。
P("月份章节标题",
  "monthSectionName(){return`${this.getMonth((new Date).getUTCMonth())} ${(new Date).getUTCFullYear()}`}",
  "monthSectionName(){return`${(new Date).getUTCFullYear()}年${(new Date).getUTCMonth()+1}月`}",
  1)

# --- 4. 报告页面 ----------------------------------------------------------
P("AIV 页面", 'AIV:"Wikipedia:Administrator intervention against vandalism"', f'AIV:"{PAGE_AIV}"', 1)
P("UAA 页面", 'UAA:"Wikipedia:Usernames for administrator attention"', f'UAA:"{PAGE_UAA}"', 1)
P("RFPP 页面", 'RFPP:"Wikipedia:Requests for page protection/Increase"', f'RFPP:"{PAGE_RFPP}"', 1)
# AIV：zhwiki 的格式是
#   == 用户名 ==
#   * '''{{vandal|用户名}}'''
#   * 理由
#   * 发现人：~~~~
# 且新报告放在第一个 h2 之前。MediaWiki 的 section=0 + appendtext 正好是
# "追加到第 0 节末尾"，也就是第一个 h2 之前。
# 去重：看有没有以该用户名为标题、且尚未出现 AIV_HANDLED_MARK 的章节。
# 注意：必须排在下面“报告理由”替换之前，因为这段代码里含有被替换的英文原文。
AIV_OLD = (
    r'let s=" ";if\("Vandalism past final warning"===n\.reason&&0==n\.summary\)'
    r'.*?"User has already been reported to AIV\."\}\}\)'
)
AIV_NEW = (
    'return await e.api.append(i.WikiShield.config.pages.AIV,0,(0,o.fullTrim)('
    "`\\n== ${t.user.name} ==\\n* '''{{vandal|${t.user.name}}}'''"
    '\\n* ${n.reason}${n.summary?`：${n.summary}`:""}\\n* 发现人：~~~~\\n`),'
    'e.api.summary(`Reporting ${e.api.user(t.user.name)}`),'
    'n=>{const s=e.util.getPageSections(n).find(e=>e.title===t.user.name);'
    'return{valid:!(s&&!s.content.includes("%s")),reason:"该用户已被举报。"}})' % AIV_HANDLED_MARK
)
P("AIV 举报（新章节、插在第一个 h2 前、去重）", AIV_OLD, lit(AIV_NEW), 1, regex=True)

# 警告历史里的时间戳：01:23, 5 December 2026 (UTC) -> 2026年12月5日 (六) 01:23 (UTC)
TS_OLD = (
    re.escape(r'r=a.match(/(\d{2}:\d{2}.*?\d{4} \(UTC\))/);let o=')
    + r'.*?' + re.escape('}else o=null;')
)
TS_NEW = (
    r'r=a.match(/(\d{4})年(\d{1,2})月(\d{1,2})日 \([^)]*\) (\d{2}):(\d{2}) \(UTC\)/);'
    r'let o=r?new Date(Date.UTC(+r[1],+r[2]-1,+r[3],+r[4],+r[5])).toUTCString():null;'
)
P("警告历史时间戳（中文格式）", TS_OLD, lit(TS_NEW), 1, regex=True)

# UAA：zhwiki 格式
#   *{{user-uaa|1=用户名}} &ndash; 理由。--~~~~
# 仍追加到页面末尾（没给出插入位置的要求）。
# 去重：整页里是否已有同一个 {{user-uaa|1=用户名}}。
# 同样必须排在“报告理由”替换之前（里面保留了 "Offensive username" 的比较，之后会被一并替换）。
UAA_OLD = (
    r'const s="Offensive username"===n\.reason\?"offensive username":e\.api\.user\(t\.user\.name\);'
    r'.*?"User has already been reported to UAA\."\}\}\)'
)
UAA_NEW = (
    'const s="Offensive username"===n.reason?"侮辱性用户名":e.api.user(t.user.name);'
    'return await e.api.append(i.WikiShield.config.pages.UAA,null,(0,o.fullTrim)('
    '`\\n*{{user-uaa|1=${t.user.name}}} &ndash; ${n.reason}${n.summary?`：${n.summary}`:"。"}--~~~~\\n`),'
    'e.api.summary(`Reporting ${s}`),'
    'n=>({valid:!n.includes(`{{user-uaa|1=${t.user.name}}}`),reason:"该用户已被举报。"}))'
)
P("UAA 举报（格式、去重）", UAA_OLD, lit(UAA_NEW), 1, regex=True)
P("UAA 理由：破坏性", "Disruptive username", "破坏性用户名", 2)
P("UAA 理由：侮辱性", "Offensive username", "侮辱性用户名", 2)
P("UAA 理由：宣传性", "Promotional username", "宣传性用户名", 1)
P("UAA 理由：误导性", "Misleading username", "误导性用户名", 1)

P("报告理由（内部选项值，同时出现在报告正文里）",
  "Vandalism past final warning", "已收到最后警告后仍继续破坏", 8)
P("报告理由：纯破坏账户", "Vandalism-only account", "纯破坏账户", 1)
P("报告理由：解封后继续破坏", "Vandalism after recent release of block", "封禁解除后继续破坏", 1)
# “Long-term abuse” 另有两处属于 Meta 的全域封禁/锁定，保持英文，所以连着前一项一起匹配
P("报告理由：广告机器人/被盗账户、长期滥用",
  '"Spambot or compromised account","Long-term abuse"',
  '"广告机器人或被盗账户","长期滥用"', 1)

# --- 5. 编辑摘要 -----------------------------------------------------------
# 警告留言：关于[[Special:Diff/123|你的编辑]]（[[:页面]]）
P("警告摘要前缀", '"Message about "', '"关于"', 3)
P("摘要：你的编辑（页面）",
  r"\|your edit\]\] on \[\[:\$\{(\w)\.page\.title\}\]\]",
  r"|你的编辑]]（[[:${\1.page.title}]]）", 7, regex=True)
P("摘要：你的贡献（页面）",
  r"\|your contribution\]\] on \[\[:\$\{(\w)\.page\.title\}\]\]",
  r"|你的贡献]]（[[:${\1.page.title}]]）", 3, regex=True)
P("感谢摘要", "`Thank you for [[", "`感谢[[", 1)

# 回退 / 撤销 / 恢复。原来 " by 用户" 的片段改成 "（用户）"
P("回退摘要中的 by 片段",
  '"":` by ${e.api.user(t.user.name)}`',
  '"":`（${e.api.user(t.user.name)}）`', 3)
P("回退（revert）带用户", "`Reverted edits by ${e.api.user(t.user.name)}`",
  "`回退${e.api.user(t.user.name)}的编辑`", 1)
P("回退（revert）", "`Reverted edits${i}`", "`回退编辑${i}`", 1)
P("回退（revert）善意编辑", "`Reverted [[Wp:AGF|Good faith]] edits${i}`", "`回退[[WP:AGF|善意]]编辑${i}`", 1)
P("撤销（undo）", "`Undid revision ${", "`撤销版本${", 1)
P("恢复（restore）", "`Restored revision ${e.api.revision(s)} by ${e.api.user(t.user.name)}`",
  "`恢复版本${e.api.revision(s)}（${e.api.user(t.user.name)}）`", 1)
# --- 请求保护（RFPP）：zhwiki 格式 ---------------------------------------
#   === [[:页面]] ===
#   * <small>目前保护状态：{{protection status|页面}}</small>
#   请求临时半保护：理由。~~~~
RFPP_OLD = (
    r'const s="Generic"===n\.reason\?n\.summary:.*?'
    r'"Page protection has already been requested for this page\."\}\)\)'
)
RFPP_NEW = (
    'const s="不指定"===n.reason?n.summary:`${n.reason}${n.summary?`：${n.summary}`:""}`;'
    'return await e.api.append(i.WikiShield.config.pages.RFPP,0,'
    '`\\n${(0,o.fullTrim)(`\\n=== [[:${t.page.title}]] ===\\n'
    '* <small>目前保护状态：{{protection status|${t.page.title}}}</small>\\n'
    '请求${n.duration}${n.level}${s?`：${s}`:""}。~~~~\\n`)}`,'
    'e.api.summary(`请求${n.level}：[[${t.page.title}]]`),'
    'n=>{const s=e.util.getPageSections(n).find(e=>e.title===`[[:${t.page.title}]]`);'
    'return{valid:!(s&&!s.content.includes("{{RFPP|")),reason:"该页面已有保护请求。"}})'
)
P("RFPP 请求（格式、摘要、去重）", RFPP_OLD, lit(RFPP_NEW), 1, regex=True)
P("RFPP 保护级别",
  '"Semi-protection","Extended-confirmed protection","Full protection","Move protection","Template protection"],default:"Semi-protection"',
  '"半保护","延伸确认保护","全保护","移动保护","模板保护"],default:"半保护"', 1)
P("RFPP 理由选项",
  '"Generic","Persistent vandalism","Disruptive editing","Edit warring","BLP violations","Sockpuppetry","Arbitration enforcement"],default:"Generic"',
  '"不指定","持续破坏","破坏性编辑","编辑战","生者传记问题","傀儡","仲裁执行"],default:"不指定"', 1)
P("RFPP 期限", '["Temporary","Indefinite"],default:"Temporary"', '["临时","永久"],default:"临时"', 1)

# --- 存储检查：把“移除无效警告类型”标记为预期内 --------------------------------
P("存储检查：移除无效的警告类型不算异常",
  r"this\.loadedLogger\.warn\((`Removing invalid (?:auto-report reason|favorite warning|favorite revert) \[ \$\{\w+\} \] from stored data\.`)\)",
  r"this.loadedLogger.log(\1,!0)", 7, regex=True)

# --- 存储编码：btoa/atob 只支持 Latin1，设置里一旦含中文就会抛
#     "DOMException: String contains an invalid character"，导致设置永远存不上去。
#     改为 UTF-8 安全的 base64；解码时若不是合法 UTF-8（旧数据），回退到原行为。
P("存储编码：btoa 改为 UTF-8 安全",
  'string:btoa(JSON.stringify(e))',
  'string:btoa(Array.from(new TextEncoder().encode(JSON.stringify(e)),c=>String.fromCharCode(c)).join(""))', 1)
P("存储解码：atob 改为 UTF-8 安全（兼容旧数据）",
  'JSON.parse(atob(e.trim()||"e30="))',
  'JSON.parse((s=>{try{return new TextDecoder("utf-8",{fatal:!0}).decode(Uint8Array.from(s,c=>c.charCodeAt(0)))}catch(_){return s}})(atob(e.trim()||"e30=")))', 1)

# 留言 / 报告 / 欢迎
P("发送留言", "`Message from ${e.api.username}: ${", "`来自${e.api.username}的留言：${", 2)
P("举报用户", "`Reporting ", "`举报", 4)
P("欢迎摘要", '"Welcome to Wikipedia!"', '"欢迎来到维基百科！"', 1)

# --- 6. 感谢留言（章节标题 + 模板） ---------------------------------------
P("感谢章节标题", '"Thank you!"', '"感谢！"', 2)
if THANKS_TEMPLATE:
    P("感谢模板", "{{subst:Thanks-autosign}}", "{{subst:%s}}" % THANKS_TEMPLATE, 2)


# ================================ 执行 ===================================

def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    src_path, out_path = sys.argv[1], sys.argv[2]
    with open(src_path, encoding="utf-8") as f:
        src = f.read()

    problems = []
    for desc, old, new, expected, is_re in PATCHES:
        if is_re:
            src, n = re.subn(old, new, src)
        else:
            n = src.count(old)
            src = src.replace(old, new)
        flag = "ok " if n == expected else "ERR"
        print(f"[{flag}] {desc}: 替换 {n} 处（预期 {expected}）")
        if n != expected:
            problems.append(desc)

    if "你的用户名" in LANG_BASE:
        problems.append("LANG_BASE 还没填")

    if problems:
        print("\n失败项：", *problems, sep="\n  - ")
        sys.exit(1)

    with open(out_path, "w", encoding="utf-8") as f:
        f.write(src)
    print(f"\n已写入 {out_path}")


if __name__ == "__main__":
    main()