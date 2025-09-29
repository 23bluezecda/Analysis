#!/usr/bin/env python3
from typing import Text,Dict,List,Union,Any, TypedDict, Literal, Tuple
from typing_extensions import NotRequired
import traceback
import json
import os
import inquirer
import sys

class bcolors:
	HEADER = '\033[95m'
	OKBLUE = '\033[94m'
	OKGREEN = '\033[92m'
	WARNING = '\033[93m'
	FAIL = '\033[91m'
	ENDC = '\033[0m'
	BOLD = '\033[1m'
	UNDERLINE = '\033[4m'
class dcolors:
	GRAY = '\u001b[0;30m'
	RED = '\u001b[0;31m'
	GREEN = '\u001b[0;32m'
	YELLOW = '\u001b[0;33m'
	BLUE = '\u001b[0;34m'
	PINK = '\u001b[0;35m'
	CYAN = '\u001b[0;36m'
	WHITE = '\u001b[0;37m'
	ENDC = '\u001b[0;0m'

def printWarn(text):
	print(bcolors.WARNING + text + bcolors.ENDC)
	
def printError(text):
	print(bcolors.FAIL + text + bcolors.ENDC)
	
def printOK(text):
	print(bcolors.OKGREEN + text + bcolors.ENDC)

def RepresentsInt(s):
	try: 
		int(s)
		return True
	except ValueError:
		return False
def RepresentsFloat(s):
	try: 
		float(s)
		return True
	except ValueError:
		return False

class TEXTMAP_COLUMNS:
	ENGLISH =  0
	CHINESE =  1
	JAPANESE = 2
	KOREAN = 3
	ENGLISH_RE = 4
	PORTUGUESE = 5
	MTL_CN = 6
	MTL_JA = 7
	#EN_ABRIDGED = 8 #Probably will never be used

	LENGTH_COLUMNS = 7

	@staticmethod
	def str(n:int)->str:
		return [
			"English",
			"Chinese",
			"Japanese",
			"Korean (Machine Translation)"
			"English (Retranslated)",
			"Portuguese",
			"Chinese (MTL CN -> EN)",
			"Japanese (MTL JA -> EN)"
		][n]

	@staticmethod
	def toShortLang(n:int):
		return [
			"en",
			"zh",
			"ja",
			"kr_mtl"
			"en_re",
			"pt",
			"zh_mtl",
			"ja_mtl"
		][n]
	
	@staticmethod
	def toList():
		return [
			"en",
			"zh",
			"ja",
			"kr_mtl"
			"en_re",
			"pt",
			"zh_mtl",
			"ja_mtl"
		]
	
	@staticmethod
	def toDict():
		return {item: index for index, item in enumerate(TEXTMAP_COLUMNS.toList())}


class TextMapManager:
	origLangs = {"en_re":"en", "pt":"jp","en_abridged":"en"}
	columns:List[str] = ['en','cn','jp','en_re','pt','deepl_cn','deepl_jp']
	
	def __init__(self) -> None:
		self.full:Dict[int,list] = {}
		"""VSCode is not smart enough to deduce the type for this but it's a Dict indexed by Textmap ID, then List:[str|None]"""

		self.cust_langs:Dict[str,Dict[str,str]] = {"en_re":{},"pt":{}, "en_abridged":{}}

	def load_textmap(self,
			make_empty_strings_null:bool=True,
			#swap_newline_char:bool=False,
			textmap_path:str = "TextMap_aio.tsv"
		):
		"""Loads the TextMap. Column indexes can be found using TEXTMAP_COLUMNS enum.

		Args:
			merge_retranslation (bool, optional): Overwrites english column with retranslated english. Defaults to False.
			load_mtl (bool, optional): Load machine translation from deepl_translations.json into columns 5 and 6 (TEXTMAP_COLUMNS.MTL_CN, TEXTMAP_COLUMNS.MTL_JA). Defaults to False.
			overwrite_empty_english (bool, optional): If text is missing in the english column, overwrites it with the deepl one. Defaults to True. Requires load_mtl=True.
			make_empty_strings_null: What do you think it does?
			swap_newline_char: Replace #n with //n.
			textmap_path: Override the path to load the textmap. Defaults to TextMap_aio.tsv
		Returns:
			dict[int,list]: _description_
		"""	
		textMap:dict[int,list] = {}
		if os.path.exists(textmap_path):
			with open(textmap_path,'r',encoding='utf-8') as f:
				f.readline() # skip line 1
				lineNumber = 2
				while True:
					line = f.readline()
					if not line:
						break
					try:
						lineSplit=line.split('\t')
						lineSplit[-1]=lineSplit[-1].rstrip() #Strip newline char
						textMap[int(lineSplit[0])]=lineSplit[1:] #Discard 1st column (the ID)
					except:
						printError(f"Ignoring malformed line {lineNumber} in {textmap_path}: "+line.rstrip())
					lineNumber+=1


		# Is there any good reason to be making empty strings null other than checking if a line has
		# an existing translation or not? If a string is empty it should still fall back to the empty
		# chinese one...
		for _id in textMap:
			for i in range(len(textMap[_id])):
				#Chinese MUST NOT be None, so only set it to none for other languages.
				if textMap[_id][i] == "XXX" or  textMap[_id][i] == "xxx" or textMap[_id][i] == "TEXT":
					if make_empty_strings_null:
						textMap[_id][i] = None
					else:
						textMap[_id][i]=""
				elif make_empty_strings_null and i != TEXTMAP_COLUMNS.CHINESE and textMap[_id][i] == "":
					textMap[_id][i]=None


		print("Loading retranslations/custom translations...")
		for lang in TEXTMAPMAN.cust_langs.keys():
			fName ="TextMap_retranslated_"+lang+".json"
			if os.path.exists(fName):
				with open(fName,'r') as f:
					TEXTMAPMAN.cust_langs[lang] = json.load(f)
					#TEXTMAPMAN.langs[lang]["LANGUAGE"]=lang
					#print(TEXTMAPMAN.langs[lang])
			else:
				print("The textmap for language "+lang+" does not exist. If this is the first run, ignore this message.")
		
		self.full = textMap
		#return textMap

	def getLangColumn(self,lang:str)->int:
		return self.columns.index(lang)

	def getOrigLang(self,lang:str)->int:
		return self.columns.index(self.origLangs[lang])


	def setNewKey(self,lang:str,fakeKey:str,value:str):
		self.cust_langs[lang][fakeKey]=value
		#self.full[key][self.columns[lang]]=value
		pass

	#def getKey(self,key:int)->dict:
	def getFirstValidLanguageText(self,key:int,lang:str) -> str:
		langCol = self.getLangColumn(lang)
		if key in self.full:
			for i in [langCol,3,1,2]: #chosen language, en_re, cn, jp
				if self.full[key][i]:
					return self.full[key][i]
			return f"No text for key {key}?"
		#return "Key not found in TextMap."
		return str(key)
	
	def getKey(self,key:int, include_empty:bool=True) -> Dict[str,str]:
		if key not in self.full:
			return {}
		
		text = self.full[key]
		v = {}
		langs = ['en','cn','jp']
		for col in range(len(langs)):
			lang = langs[col]
			if text[col]:
				v[lang] = text[col]
			elif include_empty:
				v[lang] = "(no text)"
		
		fakeKey = str(key)
		for cust_lang in self.cust_langs:
			if fakeKey in self.cust_langs[cust_lang]:
				v[cust_lang] = self.cust_langs[cust_lang][fakeKey]
		return v
	
	@staticmethod
	def ggz_format_string(string: str) -> str:
		split = string.split("#")
		if len(split)==1:
			return string
		
		newString = ""
		for s in split:
			if len(s)==0:
				continue
			newString+=dcolors.YELLOW+"#"
			if s.startswith("!ALB"):
				end = s.find(")",5)+1
				newString+=s[:end]+dcolors.ENDC+s[end:]
			elif RepresentsInt(s[0]):
				cut = 1
				if len(s)>1 and s[1]=="%":
					cut = 2
				newString+=s[:cut]+dcolors.ENDC+s[cut:]
			else:
				#print("Badly formatted string? No integer following #: "+string)
				newString+=dcolors.ENDC+s
		return newString

	@staticmethod
	def formatLangMessage(textmapValue: Dict[str,str])->str:
		"""Given a dictionary indexed by strings,
		returns a string that lays them out line by line
		with highlighting.
		Example:
		[en] This is English
		[ja] This is Japanese
		"""
		try:
			newStr = "```ansi"
			for l in textmapValue:
				formatted = TextMapManager.ggz_format_string(textmapValue[l])
				newStr+=f"\n{dcolors.BLUE}[{l}]{dcolors.ENDC} {formatted}"
			newStr+="```"
			return newStr
		except Exception as e:
			newStr = "Error formatting this message, go yell at HaXX0r...\n"
			newStr += "```"+traceback.format_exc()+"```\n```ansi"
			for l in textmapValue:
				newStr+=f"\n{dcolors.BLUE}[{l}]{dcolors.ENDC} {textmapValue[l]}"
			newStr+="```"
			return newStr

class Episode(TypedDict):
	name:str
	name_multilang:NotRequired[List[Any]]
	parts:str
	description:NotRequired[Any]
	description_multilang:NotRequired[list]
	part_names:NotRequired[List[Union[str,None]]]
	#mission_id:NotRequired[List[Union[int,None]]] #This honestly shouldn't even be here because it's a pain to support compared to just editing the script
	#night:NotRequired[List[bool]]
	permalink:NotRequired[str]

class Chapter(TypedDict):
	name:str
	name_multilang:NotRequired[List[Any]]
	name_short:NotRequired[str]
	episodes:List[Episode]
	color:NotRequired[str]

class StoryDatabase(TypedDict):
	main:List[Chapter]
	event:List[Chapter]
	side:List[Chapter]
	crossover:List[Chapter]

class DatabaseManager:
	def __init__(self,chapterDatabase:dict, characterDatabase:dict) -> None:
		#print(database.keys())
		self.chapterDatabase=chapterDatabase
		self.story:StoryDatabase = chapterDatabase['story']
		self.routing = chapterDatabase['routing']

		self.reverseNameMapping:Dict[str,Dict[str,List[int]]] = {"en":{},"jp":{},"cn":{}}
		for speakerNumFake in characterDatabase['speakers']:
			realSpeakerNum = int(speakerNumFake)
			if realSpeakerNum==0: #Skip empty
				continue
			names:List[str] = characterDatabase['speakers'][speakerNumFake]
			#print(names)
			for i in range(3):
				name:str = names[i]
				#print(name)
				if name in self.reverseNameMapping[TextMapManager.columns[i]]:
					self.reverseNameMapping[TextMapManager.columns[i]][name].append(realSpeakerNum)
				else:
					self.reverseNameMapping[TextMapManager.columns[i]][name]=[realSpeakerNum]


if __name__ == "__main__":
	TEXTMAPMAN = TextMapManager()
	TEXTMAPMAN.load_textmap(True,"TextMap_aio.tsv")
	#database:dict = {}
	with open('../chapterDatabase.json','r') as f:
		with open('../database.json','r') as ff:
		#database = json.load(f)
			DATABASEMAN = DatabaseManager(json.load(f),json.load(ff))

	#chapter = input("Enter chapter: ")
	prompt = [
		inquirer.List("Chapter",
			message="Select Chapter",
			choices=[ch['name'] for ch in DATABASEMAN.story['side']]
		)
	]
	promptResult = inquirer.prompt(prompt)
	if promptResult is None:
		sys.exit(-1)
	chapter = promptResult['Chapter']
	language = "en_re"

	fire_moth = DATABASEMAN.story['side']
	for ch in fire_moth:
		if chapter==ch['name']:
			msg = language+" Coverage of "+chapter+": ```\n"
			#ch_coverage:Dict[str,Tuple[int,int]] = {}

			all_part_total = 0
			all_part_translated = 0

			only_main_part_total = 0
			only_main_part_translated = 0

			longest = 0
			for ep in ch['episodes']:
				longest = max(longest,len(ep['name']))

			for ep in ch['episodes']:

				total = 0
				translated = 0

				with open('../avgtxt/'+ep['parts'],'r') as f:
					#print("Opened "+fileName)
					chapterFull:Dict[str,List] = json.load(f)
					for partNum,structuredLines in chapterFull.items():
						for cmnd in structuredLines:
							if cmnd[0]=="msg" or cmnd[0]=="choice":
								if not isinstance(cmnd[1],int) or cmnd[1]<1:
									continue
								if str(cmnd[1]) in TEXTMAPMAN.cust_langs[language]:
									translated+=1
								total+=1

				msg+= "\n"+ep['name'].ljust(longest)+ f"  {translated/total*100:2.2f}% {translated}/{total}"

				all_part_translated+=translated
				all_part_total+=total

				if "(Sub)" not in ep['name']:
					only_main_part_translated+=translated
					only_main_part_total+=total
				#ch_coverage[ep['name']] = (translated,total)
			if only_main_part_total != all_part_total:
				msg+= f"\nMain parts coverage: {only_main_part_translated/only_main_part_total*100:2.2f}% ({only_main_part_translated}/{only_main_part_total})\n"
			msg+= f"Total coverage: {all_part_translated/all_part_total*100:2.2f}% ({all_part_translated}/{all_part_total})"
			msg+="```\n"
			print(msg)
			break