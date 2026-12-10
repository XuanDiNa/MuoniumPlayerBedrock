"""Translate settings presentation while preserving choice/category identities."""
import re

UI='com.muoniumplayer.bedrock.UiLanguage'

def apply(rel,text):
    if rel.endswith('/SPlayerSettingsSheet.java'):
        for expression in ['entry.getLabel()','entry.description','entry.getValueText()']:
            text=re.sub(r'(?<![\w.])'+re.escape(expression),UI+'.hud('+expression+')',text)
        # Selection and stored category/choice values remain untranslated.
        text=text.replace('String current = '+UI+'.hud(entry.getValueText());','String current = entry.getValueText();')
        text=text.replace(', category.title,',', '+UI+'.tr(category.title),')
        text=text.replace(', category.title,\n',', '+UI+'.tr(category.title),\n')
        text=text.replace(', group.title,',', '+UI+'.tr(group.title),')
        text=text.replace('font(u(14), false), choice,','font(u(14), false), '+UI+'.hud(choice),')
    if '/hudstudio/' in rel:
        for expression in ['row.entry.getLabel()','row.entry.description']:
            text=re.sub(r'(?<![\w.])'+re.escape(expression),UI+'.hud('+expression+')',text)
        text=re.sub(r'(?<![\w.])(?:slot\.item\.title|selected\.title|item\.title)',
                    lambda m:UI+'.tr('+m[0]+')',text)
        if rel.endswith(('/StudioPanel.java','/StudioControls.java')):
            for expression in ['entry.description','entry.getValueText()']:
                text=re.sub(r'(?<![\w.])'+re.escape(expression),UI+'.hud('+expression+')',text)
            text=text.replace('{group.title, entries}','{'+UI+'.tr(group.title), entries}')
            if rel.endswith('/StudioPanel.java'):
                # categoryOf returns stable model titles, not display text.
                text=text.replace('return text == null || text.isEmpty() ? "执行" : text;',
                    'return text == null || text.isEmpty() ? '+UI+'.tr("执行") : text;')
        if rel.endswith('/StudioPopupPainter.java'):
            text=text.replace('StudioDraw.text(font, choices[i],','StudioDraw.text(font, '+UI+'.hud(choices[i]),')
    return text
