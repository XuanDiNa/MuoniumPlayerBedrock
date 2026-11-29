"""Offline-only translation draft builder, not part of the player/build runtime.

Use a separately downloaded, pinned NLLB CTranslate2 model. This script never
downloads a model or sends UI text to a service. Reviewed overrides and existing
regional translations win when language_catalog.py assembles the final packs.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT=Path(__file__).resolve().parents[1]
LANGUAGES={'ja-JP':'jpn_Jpan','ko-KR':'kor_Hang','id-ID':'ind_Latn','vi-VN':'vie_Latn'}
SEPARATORS=re.compile(r'(\s+·\s+|;\s+|\n|(?<=\.)\s+)')
FORMATS=re.compile(r'%(?:\.\d+)?[dsf]')


def parts(text):
    return SEPARATORS.split(text)


def draft(model,dependencies,output):
    sys.path.insert(0,str(dependencies.resolve()))
    import ctranslate2
    import sentencepiece
    tokenizer=sentencepiece.SentencePieceProcessor(model_file=str(model/'sentencepiece.bpe.model'))
    translator=ctranslate2.Translator(str(model),device='cpu',compute_type='int8',inter_threads=1,intra_threads=4)
    english=json.loads((ROOT/'jvm/src/main/resources/muonium/lang/en-US.json').read_text(encoding='utf-8'))
    segments=sorted({piece.strip() for value in english.values() for i,piece in enumerate(parts(value))
                     if i%2==0 and piece.strip() and re.search('[A-Za-z]',piece)})
    output.mkdir(parents=True,exist_ok=True)
    for tag,prefix in LANGUAGES.items():
        cache=output/(tag+'-segments.json')
        values=json.loads(cache.read_text(encoding='utf-8')) if cache.exists() else {}
        pending=[piece for piece in segments if piece not in values]
        for start in range(0,len(pending),32):
            batch=pending[start:start+32]
            encoded=[['eng_Latn']+tokenizer.encode(text,out_type=str)+['</s>'] for text in batch]
            results=translator.translate_batch(encoded,target_prefix=[[prefix]]*len(batch),beam_size=3,
                max_decoding_length=256,replace_unknowns=True)
            for source,result in zip(batch,results):
                tokens=[t for t in result.hypotheses[0] if t not in {prefix,'</s>','<s>'}]
                values[source]=tokenizer.decode(tokens).strip()
            cache.write_text(json.dumps(values,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
            print(f'{tag}: {min(start+32,len(pending))}/{len(pending)} segments',flush=True)
        catalog={}
        issues=[]
        for key,text in english.items():
            translated=[]
            for i,piece in enumerate(parts(text)):
                if i%2:translated.append(piece);continue
                core=piece.strip()
                before=piece[:len(piece)-len(piece.lstrip())]
                after=piece[len(piece.rstrip()):]
                translated.append(before+values.get(core,core)+after)
            value=''.join(translated)
            if not value.strip() or FORMATS.findall(text)!=FORMATS.findall(value):
                issues.append({'key':key,'english':text,'draft':value})
            catalog[key]=value
        (output/(tag+'.json')).write_text(json.dumps(catalog,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        (output/(tag+'-issues.json')).write_text(json.dumps(issues,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        print(f'{tag}: {len(catalog)} entries; {len(issues)} require format review',flush=True)
    manifest={'model':'JustFrederik/nllb-200-distilled-600M-ct2-int8',
        'revision':'302d78f00e6fdb50a1064059df7c392b735e9d05',
        'modelSha256':hashlib.sha256((model/'model.bin').read_bytes()).hexdigest(),
        'toolVersions':{'ctranslate2':ctranslate2.__version__,'sentencepiece':sentencepiece.__version__},
        'inputSha256':hashlib.sha256((ROOT/'jvm/src/main/resources/muonium/lang/en-US.json').read_bytes()).hexdigest(),
        'offlineInference':True,'uiTextUploaded':False,'nativeSpeakerReviewed':False}
    (output/'provenance.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--model',type=Path,required=True)
    parser.add_argument('--dependencies',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();draft(args.model,args.dependencies,args.output)
