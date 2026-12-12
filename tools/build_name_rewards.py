"""Render bilingual player documentation from the reviewed public name table."""
import argparse
from html import escape
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def outputs():
    data = json.loads((ROOT / 'site/name-rewards.json').read_text())
    entries = data['entries']
    if data['schema'] != 1 or len(entries) != 13 or len({e['english'] for e in entries}) != 13:
        raise ValueError('Expected thirteen unique starting-name rewards')
    triggers = [c for e in entries for c in e['triggers']]
    if len(set(triggers)) != len(triggers) or any(len(c) != 1 for c in triggers):
        raise ValueError('Chinese triggers must be unique single characters')
    results = {}
    for en in (False, True):
        title = 'Starting-name rewards' if en else '命名奖励完整表'
        intro = ('Rewards are granted when creating a new character. Each character receives at most one reward; existing characters do not receive rewards retroactively.' if en else
                 '奖励在创建新角色时发放，每个角色只领取一项；已有角色不会追发。')
        english = ('Enter the complete English name exactly as shown, including letter case. An extra letter or space will not match.' if en else
                   '英文名须完整输入表中的原名，并区分大小写；多字、少字或增加空格均不匹配。')
        chinese = ('Chinese edition only: a Chinese name may contain a listed trigger anywhere. Scan from left to right; the first matching character selects the only reward. Only one character from a pair is needed.' if en else
                   '中文专用版：姓名任意位置包含表中一个触发字即可。同一格中的两个字任选其一；从左到右采用第一个命中的触发字，只发放一项奖励。')
        editions = ('The European multilingual Plus edition uses the English names. Chinese triggers and pinyin naming belong to the separate Chinese edition. This table describes the indicated Plus release; it does not imply that every older patch implements Chinese triggers.' if en else
                    '欧版多语言 Plus 使用英文原名；中文触发字及拼音起名属于独立的中文专用版。此表对应标注的 Plus 发行版，不表示所有历史补丁均已接入中文触发字。')
        examples = ('Examples in the Chinese edition: 小蛇 and 毒月 grant Poison resistance +30. 灵火 grants DEX +5 because 灵 appears before 火; rewards do not stack.' if en else
                    '示例：「小蛇」「毒月」均获得毒抗性＋30；「灵火」先命中「灵」，因此获得灵巧＋5，不再叠加火抗性奖励。')
        controls = ('Chinese naming: Select enters pinyin, A enters/selects, L/R move the name cursor, B deletes. With candidates, Select selects/pages candidates; without candidates it returns to English. Up to four Chinese characters.' if en else
                    '中文起名：Select 进入拼音，A 输入或选字，L／R 移动姓名光标，B 删除。有候选时 Select 选字或翻页，无候选时返回英文，最多四个汉字。')
        columns = ('English name', 'Chinese trigger (choose one)', 'Starting reward') if en else ('英文原名', '中文触发字（任选其一）', '开局奖励')
        rows = [[e['english'], '、'.join(e['triggers']), e['reward_en' if en else 'reward']] for e in entries]
        md = f'# {title}\n\n{data["edition_version"]}\n\n' + '\n\n'.join([intro, english, chinese, editions, examples, controls]) + '\n\n'
        md += '| ' + ' | '.join(columns) + ' |\n| --- | --- | --- |\n'
        md += ''.join('| `' + r[0] + '` | ' + r[1] + ' | ' + r[2] + ' |\n' for r in rows)
        md += '\nBHE · ' + ('References and thanks' if en else '参考与致谢') + ': [MatyMeatBoy/SS2Decomp](https://github.com/MatyMeatBoy/SS2Decomp).\n'
        results['docs/name-rewards' + ('.en' if en else '') + '.md'] = md
        name = 'name-rewards' + ('.en' if en else '') + '.html'
        home = 'index.en.html' if en else 'index.html'; plus = 'plus.en.html' if en else 'plus.html'
        doc = 'name-rewards.en.md' if en else 'name-rewards.md'
        head = ''.join('<th scope="col">' + escape(c) + '</th>' for c in columns)
        body = ''.join('<tr>' + ''.join('<td>' + ('<code>' + escape(c) + '</code>' if i == 0 else escape(c)) + '</td>' for i,c in enumerate(r)) + '</tr>' for r in rows)
        paragraphs = ''.join('<p>' + escape(s) + '</p>' for s in [intro, english, chinese, editions])
        results['site/' + name] = f'''<!doctype html><html lang="{'en' if en else 'zh-CN'}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title} · Shining Soul II Plus</title><link rel="stylesheet" href="style.css"><script src="language.js"></script><style>.intro{{padding:3rem 0 1.5rem}}h1{{font-size:clamp(2.2rem,6vw,4rem);letter-spacing:-.04em}}.panel{{margin:1rem 0}}p+p{{margin-top:.8rem}}.rewards{{width:100%;border-collapse:collapse}}th,td{{text-align:left;padding:.75rem .5rem;border-bottom:1px solid var(--line)}}td:first-child{{white-space:nowrap}}th{{color:var(--accent)}}@media(max-width:40rem){{th,td{{padding:.6rem .35rem;font-size:.9rem}}}}</style></head><body><header class="top"><div class="wrap top-inner"><a class="brand" href="{home}">{'Shining Soul II' if en else '光明之魂 2'}</a><nav><a href="{plus}">{'Plus guide' if en else 'Plus 功能'}</a><button class="lang-toggle" type="button" onclick="ss2Language(window.SS2_LANG==='en'?'zh':'en')">中文 / English</button></nav></div></header><main class="wrap"><section class="intro"><p class="eyebrow">{data['edition_version']}</p><h1>{title}</h1></section><section class="panel">{paragraphs}</section><section class="panel"><table class="rewards"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></section><section class="panel"><h2>{'Examples and naming controls' if en else '示例与起名操作'}</h2><p>{escape(examples)}</p><p>{escape(controls)}</p></section><p><a href="https://github.com/ffta-decomp/shining-soul-2-cn/blob/main/docs/{doc}">{'Markdown document' if en else '查看 Markdown 文档'}</a> · <a href="name-rewards.json">{'Reward data' if en else '奖励数据'}</a></p></main><footer class="wrap footer">BHE · <a href="https://github.com/MatyMeatBoy/SS2Decomp">{'Decompilation reference and thanks' if en else '反编译参考与致谢'}: MatyMeatBoy/SS2Decomp</a></footer></body></html>'''
    return results


def generate(check=False):
    for name, content in outputs().items():
        target = ROOT / name
        if check:
            if not target.exists() or target.read_text() != content:
                raise ValueError(f'Outdated name reward document: {name}')
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check', action='store_true')
    generate(p.parse_args().check)
