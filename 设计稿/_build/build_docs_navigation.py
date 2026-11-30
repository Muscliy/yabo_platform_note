"""Build a self-contained reading prototype from the current Markdown sources."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOMAIN = '调研/开发需求/绩效管理/'
DOCUMENTS = [
    ('guide', '开发总导航', '规范与入口', '开发导航.md'),
    ('standard', '文件管理规范', '规范与入口', '项目文件管理规范.md'),
    ('mapping', '雅博现有位置', '规范与入口', '开发文档约定.md'),
    ('registry', '统一需求索引', '规范与入口', '需求索引.md'),
    ('meeting', '整理一次调研', '调研整理', '模板/调研记录/会议纪要模板.md'),
    ('confirmation', '记录逐项确认', '调研整理', '模板/调研记录/确认记录模板.md'),
    ('handoff', '绩效管理总览', '绩效管理', DOMAIN + 'README.md'),
    ('terms', '共用业务术语', '绩效管理', DOMAIN + 'GLOSSARY.md'),
    ('model', '业务对象与关系', '绩效管理', DOMAIN + '业务模型.md'),
    ('requirements', '已确认需求与规则', '绩效管理', DOMAIN + '需求与规则.md'),
    ('implementation', '系统职责与实现入口', '绩效管理', DOMAIN + '系统职责与实现.md'),
    ('acceptance', '验收清单', '绩效管理', DOMAIN + '验收清单.md'),
]


def build() -> Path:
    documents = [
        {'id': key, 'title': title, 'group': group, 'path': relative,
         'markdown': (ROOT / relative).read_text(),
         'template': relative.startswith('模板/')}
        for key, title, group, relative in DOCUMENTS
    ]
    data = json.dumps(documents, ensure_ascii=False).replace('<', '\\u003c')
    template = Path(__file__).with_name('docs_navigation.template.html').read_text()
    destination = ROOT / '设计稿/开发文档导航体验.html'
    destination.write_text(template.replace('__DOCUMENTS__', data))
    return destination


if __name__ == '__main__':
    print(build())
