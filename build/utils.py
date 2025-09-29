#!/usr/bin/env python3
from enum import Enum, IntEnum
import os
import json as JSON
#from typing import Dict,List,Any, Union, Literal, Tuple, TypedDict
#from typing_extensions import NotRequired

class LANGUAGE(IntEnum):
	TEXT_ID = 0
	ENGLISH = 1
	CHINESE = 2
	JAPANESE = 3
	KOREAN = 4
	#Korean is reused for English Retranslated
	TCHINESE = 5
	#Short for "Traditional Chinese"
	MTL_CHINESE = 6
	MTL_ENGLISH = 7


# import functools
# class AmaryllisCrypt:

# 	@staticmethod
# 	def crypt_old(salt, text):
# 		def text_to_chars(text):
# 			return [ord(c) for c in text]
		
# 		def byte_hex(n):
# 			return f"{n:02X}"
		
# 		def apply_salt_to_char(code):
# 			return functools.reduce(lambda a, b: a ^ b, text_to_chars(salt), code)
		
# 		return "".join(byte_hex(char) for char in (apply_salt_to_char(ord(c)) for c in text))
	
# 	@staticmethod
# 	def crypt(text, key):
# 		pass


class bcolors:
	HEADER = '\033[95m'
	OKBLUE = '\033[94m'
	OKGREEN = '\033[92m'
	WARNING = '\033[93m'
	YELLOW = '\033[93m'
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

def printWarn(text: str):
	print(bcolors.WARNING + text + bcolors.ENDC)
	
def printError(text: str):
	print(bcolors.FAIL + text + bcolors.ENDC)
	
def printOK(text: str):
	print(bcolors.OKGREEN + text + bcolors.ENDC)

def intTryParse(value, errorVal=-1):
	try:
		return int(value)
	except:
		return errorVal

def floatTryParse(value, errorVal=-1):
	try:
		return float(value)
	except:
		return errorVal
		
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

def ask_yes_no(prompt:str) -> bool:
	while True:
		#print()
		resp = input(prompt+" (Yes/No): ").lower()
		if resp == "yes" or resp == "y":
			return True
		elif resp == "no" or resp == "n":
			return False
		else:
			print("Unrecognized response, type yes or no")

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

def load_textmap(
		merge_retranslation:bool=False, 
		load_mtl:bool=False, 
		overwrite_empty_english:bool=True,
		make_empty_strings_null:bool=True,
		#swap_newline_char:bool=False,
		textmap_path:str = "TextMap_aio.tsv",
		textmap_columns:dict[int,str] = {
			TEXTMAP_COLUMNS.ENGLISH_RE:"TextMap_retranslated_en_re.json",
			TEXTMAP_COLUMNS.PORTUGUESE:"TextMap_retranslated_pt.json"
		}
	) -> dict[int,list]:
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
	else:
		with open(os.path.join("GameData","TextMap_cn.tsv"),'r',encoding='utf-8') as f:
			f.readline() # skip line 1
			while True:
				line = f.readline()
				if not line:
					break
				line=line.split('\t')
				line[-1]=line[-1].rstrip() #Strip newline char
				while len(line) < TEXTMAP_COLUMNS.PORTUGUESE+1: #Should be at least 5 (EN, CN, JP, KR, TCN)
					line.append("XXX") #type: ignore
				textMap[int(line[0])]=line[1:]
				#while len(textMap[int(line[0])])
			
		#TEXT_ID	EN	CN	JP	KR	TCN
		files = {"TextMap_en.tsv":TEXTMAP_COLUMNS.ENGLISH, "TextMap_jp.tsv":TEXTMAP_COLUMNS.JAPANESE}
		for file_name in files: 
			with open(os.path.join("GameData",file_name),'r',encoding='utf-8') as f:
				f.readline() # skip line 1
				while True:
					line = f.readline()
					if not line:
						break
					line=line.split('\t')
					if len(line)<4 or not line[0].strip():
						print("Skipping invalid line with wrong number of columns (TextMap should have 4+ columns)")
						print(line)
						continue
					textID = int(line[0])
					if textID not in textMap:
						textMap[textID]=['XXX']*5
					#print(textID)
					#print(textMap[textID])
					column = files[file_name]
					textMap[textID][column]=line[column+1].rstrip()
			assert textMap[221][column]!="XXX","Failed to load textmap for language "+file_name+", are your columns correct? (Tried loading from column "+str(files[file_name]+1)+")"
		try:
			with open(os.path.join("GameData","TextMap_kr.json"),'r',encoding='utf-8') as f:
				krData = JSON.loads(f.read())
				for k in krData:
					realKey = intTryParse(k)
					if realKey>0:
						textMap[realKey][TEXTMAP_COLUMNS.KOREAN]=krData[k].replace("\n","#n")
		except Exception as e:
			printWarn("Ignoring error with korean textmap")
			print(e)

		if textmap_path == "TextMap_aio.tsv":
			with open("TextMap_aio.tsv","w",encoding='utf-8') as f:
				f.write("TEXT_ID	EN	CN	JP	KR	TCN\n")
				for textID in textMap:
					f.write(str(textID)+"\t"+"\t".join(textMap[textID])+"\n")
				print("Generated new TextMap_aio.tsv")
		else:
			printWarn("Non-default textmap path specified, not writing a new one to disk.")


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

	

	#Why is this an argument in the first place if they can specify a column to overwrite as the textmap_columns argument?
	if merge_retranslation:
		#textmap_columns["TextMap_retranslated_en_re.json"] = TEXTMAP_COLUMNS.ENGLISH
		
		#key = list(textmap_columns.keys())[list(textmap_columns.values()).index(TEXTMAP_COLUMNS.ENGLISH_RE)]
		
		#Swap keys
		textmap_columns[TEXTMAP_COLUMNS.ENGLISH] = textmap_columns.pop(TEXTMAP_COLUMNS.ENGLISH_RE)

	print("Loading retranslations/custom translations...")
	for n,fn in textmap_columns.items():
		if not fn:
			continue

		#Why wouldn't we throw an exception here? It's the user's fault.
		with open(fn,'r',encoding='utf8') as f:
			textMap_retranslated = JSON.loads(f.read())
			for fakeID in textMap_retranslated:
				if fakeID=="LANGUAGE":
					continue
				tID = int(fakeID)
				if tID in textMap:
					#if n >= len(textMap[tID]):
					#	printError("Textmap contains wrong size for key "+str(tID))
					while len(textMap[tID]) < n+1:
						textMap[tID].append(None)
					textMap[tID][n] = textMap_retranslated[fakeID].replace("{","<").replace("}",">")
			print("Added "+fn+" to column "+str(n))
		#if os.path.exists(fn):
		#else:
		#	printError("The file at "+fn+" does not exist. Ignoring.")

	if load_mtl and os.path.exists("deepl_translations.json"):
		with open("deepl_translations.json",'r') as f:
			translations = JSON.load(f)
			mappings = {"zh":TEXTMAP_COLUMNS.MTL_CN,"ja":TEXTMAP_COLUMNS.MTL_JA}
			for lang in translations:
				for k in translations[lang]:
					realKey = int(k)
					if len(textMap[realKey]) < TEXTMAP_COLUMNS.LENGTH_COLUMNS+1:
						diff_len=TEXTMAP_COLUMNS.LENGTH_COLUMNS+1-len(textMap[realKey])
						if make_empty_strings_null:
							textMap[realKey]+=[None]*diff_len
						else:
							textMap[realKey]+=[""]*diff_len
					textMap[realKey][mappings[lang]]=translations[lang][k]
					if overwrite_empty_english and not textMap[realKey][TEXTMAP_COLUMNS.ENGLISH]:
						textMap[realKey][TEXTMAP_COLUMNS.ENGLISH]=translations[lang][k]
	return textMap

def write_textmap(textMap:dict, filename:str = "TextMap_aio_merged.tsv"):
	pass

def get_single_textmap_column(textmap:dict[int,list], col_num:int) -> dict[int,str]:
	n:dict[int,str] = {}
	for k,v in textmap.items():
		if col_num < len(v) and v[col_num]:
			assert isinstance(v[col_num],str)
			n[k] = v[col_num]
	return n

def ggz_format_string(string:str)->str:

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
		elif s[0]=="n" or RepresentsInt(s[0]):
			cut = 1
			if s[1]=="%":
				cut = 2
			newString+=s[:cut]+dcolors.ENDC+s[cut:]
		else:
			#print("Badly formatted string? No integer following #: "+string)
			newString+=dcolors.ENDC+s
	return newString

def get_cg_remap(reverse:bool=False) -> dict[str,str]:
	""" Get a dictionary of 10.X CG file paths mapped to their 11.X HD counterparts.

	Args:
		reverse (bool, optional): Reverse the dictionary so it maps 11.X -> 10.X file paths. Defaults to False.

	Returns:
		dict[str,str]: CG Remap Dictionary.
	"""
	kv = {}
	with open("CGRemap.tsv",'r',encoding='utf-8') as f:
		lines = f.readlines()
		for l in lines:
			if "\t" in l:
				key,val = l.split("\t",1)
				kv[key]=val.strip()
	if reverse:
		return {value: key for key, value in kv.items()}
	return kv
