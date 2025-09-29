#!/usr/bin/env python3.10
import deepl
import os
import sys
import json
from utils import bcolors
from typing import List, Any, Dict,Tuple
import re
#import string

nameFixMap:Dict[str,str] = {
	"disintegrating beast":"Honkai Beast",
	"Gakuen City":"Academy City",
	"</color=":"<color=",

	"Aklia":"Arkria",
	"Akulia":"Arkria",
	"Acria":"Arkria",
	"Akuria":"Arkria",

	"Brogna":"Bronya",
	"Bronia":"Bronya",

	"Delisa":"Theresa",
	"Emiza":"Emesa",
	"Emisha":"Emesa",
	"Horaiji Temple":"Houraiji",
	"Horaiji":"Houraiji",

	"Holopt":"Hroptr",
	"Heropot":"Hroptr",
	
	"Huberian":"Hyperion",
	
	"Phymilis":"Femiris",
	"Femilis":"Femiris",
	"Phyllis":"Femiris",

	"Ghana":"Jhana",
	"Cana":"Jhana",
	"Gana":"Jhana",

	"Kyuxiao":"Kyuushou",
	"Kuxiao":"Kyuushou",
	"Kuksiao":"Kyuushou",
	"Kuhsiao":"Kyuushou",
	"Kuoxiao":"Kyuushou",
	"JiuHsiao":"Kyuushou",
	"Jiuxiao":"Kyuushou",
	"Jiu Xiao":"Kyuushou",
	"Penglai Temple":"Houraiji",
	"Ninth Heaven":"Kyuushou",
	"Nine Heavens":"Kyuushou",
	
	"Chiana":"Kiana",
	"Kianna":"Kiana",

	"Nindi":"Ninti",
	"Nindy":"Ninti",
	"Ningti":"Ninti",
	"Ningdi":"Ninti",
	"Ninty":"Ninti",

	"Rani Ate":"Laniat",
	"Raniat":"Laniat",
	
	"Iserlin":"Estherine",
	"Isserling":"Estherine",
	"Isalyn":"Estherine",
	"Iselin":"Estherine",
	"Ethelene":"Estherine",
	
	"Shin ":"Sin", #Might get unrelated stuff but the likelihood of it being Sin is higher
	"Singh":"Sin",
	"Shing":"Sin",
	"Sin Mar":"Sin Mal",
	"Shirin":"Sirin",
	"Wakame-head":"Seaweed head",
	"Zele":"Seele",
	#"Zere":"Seele", #Might get unrelated text
}

langs = {"zh":3,"ja":4}
#If a sentence only contains these characters, filter it out
bannedSentences = set('…。!?,.…-—！')
def checkIsBanned(test_str):
	return set(test_str) <= bannedSentences

def fixImproperColorCodes(str_to_check:str, in_print_str:str="") -> Tuple[str,str]:

	#Fix begin tags
	if str_to_check.find("</color="):
		#print(translation_str[occur:])
		str_to_check = str_to_check.replace("</color=","<color=")
		in_print_str = in_print_str.replace("</color=",bcolors.OKGREEN + "<color=" + bcolors.ENDC)


	if not in_print_str:
		in_print_str=str_to_check
	#Fix incorrect color codes
	str_to_check = re.sub(r"<(color=#.{6}).*?>",r"<\1FF>",str_to_check, flags=re.IGNORECASE)
	in_print_str = re.sub(r"<(color=#.{6}).*?>",bcolors.OKGREEN + r"<\1FF>"+bcolors.ENDC, in_print_str, flags=re.IGNORECASE)

	#Now fix end tags
	idx = 0
	print_str_idx = 0

	while True:
		idx = str_to_check.find("</color",idx)
		if idx < 0:
			break

		idx+=7
		if idx >= len(str_to_check):
			str_to_check+=">"
			in_print_str+=bcolors.OKGREEN+">"+bcolors.ENDC
			break
		elif str_to_check[idx]!=">":
			str_to_check = str_to_check[:idx]+">"+str_to_check[idx:]

			print_str_idx = str_to_check.find("</color",print_str_idx)
			in_print_str = in_print_str[:print_str_idx+7]+bcolors.OKGREEN+">"+bcolors.ENDC+in_print_str[print_str_idx+7:]
			print_str_idx+=9
	return str_to_check,in_print_str


if __name__ == "__main__":

	if len(sys.argv)<2:
		print("Usage: "+sys.argv[0]+" <file.json> <part number>")
		#print("Add --force at the end to replace existing lines")
		sys.exit(1)


	translations:Dict[str,Dict[str,str]] = {"zh":{},"ja":{}}
	if os.path.exists("deepl_translations.json"):
		with open("deepl_translations.json",'r') as f:
			translations = json.load(f)

	translator = deepl.Translator(os.environ['DEEPL_API_KEY'])
	usage = translator.get_usage()
	print("Used "+str(usage.character.count)+" of "+str(usage.character.limit)+".")
	with open(sys.argv[1],'r') as f:
		chapterFull:Dict[str,List] = json.load(f)
		if len(sys.argv) > 2:
			partsToConvert = [sys.argv[2]]
		else:
			print("No parts specified, translating the whole chapter.")
			partsToConvert = chapterFull.keys()
		for i in partsToConvert:
			structuredLines = chapterFull[i]
			for cmnd in structuredLines:
				if cmnd[0]=="msg":
					if checkIsBanned(cmnd[3]):
						print("Skipping this message, contains no text: "+cmnd[3])
						continue
					elif cmnd[1] < 1:
						print("Line has an invalid key, no need to translate: "+str(cmnd))
						continue
					for l in langs:
						if cmnd[langs[l]]:
							if str(cmnd[1]) in translations[l]:
								k = str(cmnd[1])
								print(k+ " Skipping already translated line: "+translations[l][k])
								continue

							txt:str = cmnd[langs[l]].replace("#n","")
							if l=="ja" and cmnd[langs['zh']]==cmnd[langs["ja"]]:
								print("Japanese is identical to Chinese, skipping.")
								continue
							elif txt:
								if l == "ja":
									translation:deepl.TextResult = translator.translate_text(txt, source_lang=l,target_lang="EN-US", glossary="45805a8f-d66e-4cc5-8125-49690e2746f0") #type: ignore
								else:
									translation:deepl.TextResult = translator.translate_text(txt, source_lang=l,target_lang="EN-US", glossary="cdb68d65-9d31-489b-a886-d2cb7485ce44") #type: ignore
								
								translation_str = translation.text
								print_str = translation_str

								for word in nameFixMap:
									#word_len = len(word)
									occur = translation_str.find(word)
									if occur >= 0:
										#print(translation_str[occur:])
										translation_str = translation_str.replace(word,nameFixMap[word])
										print_str = print_str.replace(word,bcolors.OKGREEN + nameFixMap[word] + bcolors.ENDC)
								
								translation_str,print_str = fixImproperColorCodes(translation_str,print_str)

								if translation_str != translation.text:
									print(l+": "+translation.text)
								translations[l][cmnd[1]]=translation_str
								print(l+": "+print_str)
					print("")
					#break
	#			elif cmnd[0]=="choice":
	#				for c in 
	with open("deepl_translations.json",'wb') as f:
		f.write(json.dumps(translations, sort_keys=False, indent='\t', separators=(',', ': '), ensure_ascii=False).encode('utf8'))