#!/usr/bin/env python3.10
import deepl
import os
import sys
import json
from typing import List, Any, Dict,Tuple
from utils import load_textmap, intTryParse, TEXTMAP_COLUMNS

#This is JP glossary!
GLOSSARY = "45805a8f-d66e-4cc5-8125-49690e2746f0"
INPUT_LANGUAGE = TEXTMAP_COLUMNS.JAPANESE

if len(sys.argv)<3:
	print("Usage: "+sys.argv[0]+" <begin> <end>")
	print("End is inclusive.")
	sys.exit(1)

begin = intTryParse(sys.argv[1])
end = intTryParse(sys.argv[2])+1 #inclusive
if (begin < 0 or end < 0) or end < begin:
	print("invalid begin/end")
	sys.exit(1)


#If a sentence only contains these characters, filter it out
bannedSentences = set('…。!?,.…-—！')
def checkIsBanned(test_str):
    return set(test_str) <= bannedSentences

translations:Dict[str,Dict[str,str]] = {"zh":{},"ja":{}}
if os.path.exists("deepl_translations.json"):
	with open("deepl_translations.json",'r') as f:
		translations = json.load(f)

textMap:Dict[int,List[Any]] = load_textmap(make_empty_strings_null=False)

translator = deepl.Translator(os.environ['DEEPL_API_KEY'])
usage = translator.get_usage()
print("Used "+str(usage.character.count)+" of "+str(usage.character.limit)+".")
for i in range(begin,end):
	if i in textMap:
		text = textMap[i][INPUT_LANGUAGE]
		if not text or checkIsBanned(text) or text=="XXX":
			print("Skipping this message, contains no text: "+text)
			continue

		translation:deepl.TextResult = translator.translate_text(
			textMap[i][INPUT_LANGUAGE], 
			source_lang=TEXTMAP_COLUMNS.toShortLang(INPUT_LANGUAGE),
			target_lang="EN-US",
			glossary=GLOSSARY) #type: ignore
		print(f"[{i}] {textMap[i][TEXTMAP_COLUMNS.ENGLISH]} -> {translation.text}")
		translations[TEXTMAP_COLUMNS.toShortLang(INPUT_LANGUAGE)][str(i)]=translation.text
		#print(textMap[i][TEXTMAP_COLUMNS.ENGLISH])

with open("deepl_translations.json",'wb') as f:
	f.write(json.dumps(translations, sort_keys=False, indent='\t', separators=(',', ': '), ensure_ascii=False).encode('utf8'))