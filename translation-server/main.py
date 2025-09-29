#!/usr/bin/env python3.8
from logging import exception
import os
import sys
from typing import Text,Dict,List,Union,Any, TypedDict, Literal, Tuple

from quart import Quart, websocket, request
from quart_cors import cors

import discord
from discord.commands import Option
from discord.ext import commands, tasks
import json
import ini #https://github.com/shawarmaje/ini.py
import math
from enum import Enum, IntEnum, auto

from thefuzz import fuzz
from thefuzz import process

import traceback
#import deepl

config = ini.parse(open('config.ini','r').read())
discordChannel = int(config['discord_channel_id_en_re'])
#TODO: FIX ME!!!
discordGuilds = [932116091411497011,874572599030603856,874533107389313045]
discordChannels = [1157059088929259553,993937043363213392,1046188154274709598]
#discordGuild = int(config['discord_guild_id'])
SITE_URL = config['site_url']

#translator = deepl.Translator(os.environ['DEEPL_API_KEY'])

### FUNCTION AND CLASS DEFINITIONS GO HERE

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

class TextMapManager:
	def __init__(self) -> None:
		self.full:Dict[int,list] = {}
		"""VSCode is not smart enough to deduce the type for this but it's a Dict indexed by Textmap ID, then List:[str|None]"""

		self.cust_langs:Dict[str,Dict[str,str]] = {"en_re":{},"pt":{}, "en_abridged":{}}
		self.origLangs = {"en_re":"en", "pt":"jp","en_abridged":"en"}
		self.columns:List[str] = ['en','cn','jp','en_re','pt','deepl_cn','deepl_jp']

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
				formatted = TEXTMAPMAN.ggz_format_string(textmapValue[l])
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





class WeaponDataType(Enum):
	FIST = 0
	PISTOL_FAST = auto()
	PISTOL_HEAVY = auto()
	SHOTGUN_MULTI = auto()
	SHOTGUN_SINGLE = auto()
	NEAR_SWORD = auto()
	NEAR_SAW = auto()
	AUTOGUN = auto()
	SNIPER = auto()
	THROW = auto()
	PLACE_MINE = auto()
	PLACE_BATTERY = auto()
	PLACE_INDUCE = auto()
	PLACE_ANCIENT = auto()
	PLACE_DOLL = auto()
	PLACE_SPECIAL = auto()
	RPG = auto()
	SPRAY = auto()
	SPRAY_ACTIVE = auto()
	SPECIAL = auto()
	SPECIAL_BOW = auto()

	def to_string(val)->str:
		return ""


class WeaponDataV3Prop:
	def __init__(self,columns:List[str],colOffset:int=0):
		self.PropertyID:int=int(columns[colOffset])
		self.Param1:float = float(columns[1 + colOffset])
		self.Param2:float = float(columns[2 + colOffset])
		self.Param3:float = float(columns[3 + colOffset])
		self.Param4:float = float(columns[4 + colOffset])
		self.Param5:float = float(columns[5 + colOffset])

		self.Param1Add:float = float(columns[6 + colOffset])
		self.Param2Add:float = float(columns[7 + colOffset])
		self.Param3Add:float = float(columns[8 + colOffset])
		self.Param4Add:float = float(columns[9 + colOffset])
		self.Param5Add:float = float(columns[10 + colOffset])


class WeaponDataV3Struct:
	Name:str
	"""Do not be fooled, this is the internal name of the weapon. DisplayTitle is the TextMap ID."""
	ID:int
	Rarity:int
	Cost:int
	MaxLv:int
	ExpType:int
	SellPriceBase:int
	SellPriceAdd:int
	ExpProvideBase:int
	ExpProvideAdd:int
	BaseType:str
	Anitype:str
	BulletMod:str
	DisplayTitle:int
	DisplayDescription:int
	DisplayNumber:int
	DisplayImage:int
	DamageBase:int
	AmmoBase:int
	FireRareBase:float
	DamageAdd:float
	AmmoAdd:float
	"""This has nothing to do with the ammo capacity. I don't know what it is."""
	FireRateAdd:float
	CriticalRate:float
	MaxMissRate:float
	ShootRandAngle:int
	RetreatDistance:int
	MultiShootLineNum:int
	MultiShootFanAngle:int
	AttackRadius:int
	ArrowSpeedX:int
	DamageMinRatio:float
	RetreatMinRatio:float
	ShootFreeze:float
	ChargeTime:float
	NearAttackTriggerTime:float
	NearAttackHalfDegree:int
	NearAttackInnerFactor:float
	NearBladeHeight:int
	LimitedNumber:int
	PlaceRate:float
	CountDownTime:int
	CountDownTimeAdd:int #This field is literally never used
	PlaceRpgAttackRadius:int
	PlaceRpgDamageMinRatio:int
	PlaceRpgRetreat:int
	PlaceRPGRetreatMinRatio:int # Thanks, Mihoyo

class WeaponDataV3Dict(TypedDict):
	Name:str
	ID:int
	Rarity:int
	Cost:int
	MaxLv:int
	ExpType:int
	SellPriceBase:int
	SellPriceAdd:int
	ExpProvideBase:int
	ExpProvideAdd:int
	BaseType:str
	Anitype:str
	BulletMod:str
	DisplayTitle:int
	DisplayDescription:int
	DisplayNumber:int
	DisplayImage:int
	DamageBase:int
	AmmoBase:int
	FireRareBase:float
	DamageAdd:float
	AmmoAdd:float
	FireRateAdd:float
	CriticalRate:float
	MaxMissRate:float
	ShootRandAngle:int
	RetreatDistance:int
	MultiShootLineNum:int
	MultiShootFanAngle:int
	AttackRadius:int
	ArrowSpeedX:int
	DamageMinRatio:float
	RetreatMinRatio:float
	ShootFreeze:float
	ChargeTime:float
	NearAttackTriggerTime:float
	NearAttackHalfDegree:int
	NearAttackInnerFactor:float
	NearBladeHeight:int
	LimitedNumber:int
	PlaceRate:float
	CountDownTime:int
	CountDownTimeAdd:int #This field is literally never used
	PlaceRpgAttackRadius:int
	PlaceRpgDamageMinRatio:int
	PlaceRpgRetreat:int
	PlaceRPGRetreatMinRatio:int # Thanks, Mihoyo
	InduceFreezeTime:int
	InduceActiveRangeRadius:Any
	HPBase:Any
	HPAdd:Any
	ThrowJumpTimes:Any
	ThrowRotateSpeed:Any
	NumProps:Any
	Prop1id:Any
	Prop1Param1:Any
	Prop1Param2:Any
	Prop1Param3:Any
	Prop1Param4:Any
	Prop1Param5:Any
	Prop1Param1Add:Any
	Prop1Param2Add:Any
	Prop1Param3Add:Any
	Prop1Param4Add:Any
	Prop1Param5Add:Any
	Prop2id:Any
	Prop2Param1:Any
	Prop2Param2:Any
	Prop2Param3:Any
	Prop2Param4:Any
	Prop2Param5:Any
	Prop2Param1Add:Any
	Prop2Param2Add:Any
	Prop2Param3Add:Any
	Prop2Param4Add:Any
	Prop2Param5Add:Any
	Prop3id:Any
	Prop3Param1:Any
	Prop3Param2:Any
	Prop3Param3:Any
	Prop3Param4:Any
	Prop3Param5:Any
	Prop3Param1Add:Any
	Prop3Param2Add:Any
	Prop3Param3Add:Any
	Prop3Param4Add:Any
	Prop3Param5Add:Any
	Prop4id:Any
	Prop4Param1:Any
	Prop4Param2:Any
	Prop4Param3:Any
	Prop4Param4:Any
	Prop4Param5:Any
	Prop4Param1Add:Any
	Prop4Param2Add:Any
	Prop4Param3Add:Any
	Prop4Param4Add:Any
	Prop4Param5Add:Any
	Prop5id:Any
	Prop5Param1:Any
	Prop5Param2:Any
	Prop5Param3:Any
	Prop5Param4:Any
	Prop5Param5:Any
	Prop5Param1Add:Any
	Prop5Param2Add:Any
	Prop5Param3Add:Any
	Prop5Param4Add:Any
	Prop5Param5Add:Any
	Prop6id:Any
	Prop6Param1:Any
	Prop6Param2:Any
	Prop6Param3:Any
	Prop6Param4:Any
	Prop6Param5:Any
	Prop6Param1Add:Any
	Prop6Param2Add:Any
	Prop6Param3Add:Any
	Prop6Param4Add:Any
	Prop6Param5Add:Any
	Prop7id:Any
	Prop7Param1:Any
	Prop7Param2:Any
	Prop7Param3:Any
	Prop7Param4:Any
	Prop7Param5:Any
	Prop7Param1Add:Any
	Prop7Param2Add:Any
	Prop7Param3Add:Any
	Prop7Param4Add:Any
	Prop7Param5Add:Any
	DisplaySeries:int
	AllowClientDrop:bool
	StarPerLevelAdd:float
	StarProp:str
	DamageType:str
	drophint:int
	cutid:int
	StarUpMeta:List[int]
	groupid:int
	PersonateOn:bool
	PosterID:Any
	MaxIntimacy:Any
	PersonatedMaxIntimacy:Any
	exskill:Any
	DamageBaseCoop:Any
	DamageAddCoop:Any
	AmmoBaseCoop:Any
	AmmoAddCoop:Any
	FireRateBaseCoop:Any
	FireRateAddCoop:Any
	Prop1EXParam1:Any
	Prop1EXParam2:Any
	Prop1EXParam3:Any
	Prop1EXParam4:Any
	Prop1EXParam5:Any
	Prop1EXParam1Add:Any
	Prop1EXParam2Add:Any
	Prop1EXParam3Add:Any
	Prop1EXParam4Add:Any
	Prop1EXParam5Add:Any
	Prop2EXParam1:Any
	Prop2EXParam2:Any
	Prop2EXParam3:Any
	Prop2EXParam4:Any
	Prop2EXParam5:Any
	Prop2EXParam1Add:Any
	Prop2EXParam2Add:Any
	Prop2EXParam3Add:Any
	Prop2EXParam4Add:Any
	Prop2EXParam5Add:Any
	AssetPath:Any
	BatteryAssetPath:Any
	RPGAssetPath:Any
	BaseTypeNum:Any
	SubTypeNum:Any
	extraItem:Any


def LoadWeaponDataV3(fileName:str="WeaponDataV3.tsv")->List[WeaponDataV3Dict]:
	WeaponDataV3_tmp:List[WeaponDataV3Dict] = []
	with open(fileName,'r',encoding='utf-8') as f:
		keys = f.readline().rstrip().split("\t")
		#def reverseKeys(l:List[str])
		while True:
			line = f.readline()
			if not line:
				break
			data:WeaponDataV3Dict = {}
			values = line.rstrip().split("\t")
			for i in range(len(values)):
				key = keys[i]
				val = values[i]
				if key=="AllowClientDrop" or key=="PersonateOn":
					data[key] = (val=="1")
				if key=="StarUpMeta":
					if ";" in val:
						data[key] = [int(x) for x in val[:-1].split(";")]
					else:
						data[key]=[int(val)]
				elif RepresentsInt(val):
					data[key]=int(val)
				elif RepresentsFloat(val):
					data[key]=float(val)
				else:
					data[key]=val
			WeaponDataV3_tmp.append(data)
	return WeaponDataV3_tmp

### PROGRAM GOES HERE

TEXTMAPMAN = TextMapManager()
WeaponDataV3:List[WeaponDataV3Dict] = []

if os.path.exists("TextMap_aio.tsv"):
	with open("TextMap_aio.tsv",'r',encoding='utf-8') as f:
		f.readline() # skip line 1
		while True:
			line = f.readline()
			if not line:
				break
			#elif line.strip()=="":
			#	continue
			line=line.split('\t')
			line[-1]=line[-1].rstrip() #Strip newline char
			try:
				tID = int(line[0])
				TEXTMAPMAN.full[tID] = line[1:] #Discard 1st column (the ID)
				#if line[-1] != "" and line[-1] != "XXX":
				#	#Replace characters from renpy
				#	TextMap[tID] = line[-1].replace("{","<").replace("}",">").replace("\\n","//n")
			except:
				print("Encountered bad line: "+str(line))
				#print(line)
	for _id in TEXTMAPMAN.full:
		for i in range(len(TEXTMAPMAN.full[_id])):
			if TEXTMAPMAN.full[_id][i] == "XXX" or TEXTMAPMAN.full[_id][i] == "TEXT":
				TEXTMAPMAN.full[_id][i]=None
else:
	print("Run convertToInterpreter.py in the build tools to generate TextMap_aio.tsv!!")
	sys.exit(1)

for lang in TEXTMAPMAN.cust_langs.keys():
	fName ="TextMap_retranslated_"+lang+".json"
	if os.path.exists(fName):
		with open(fName,'r') as f:
			TEXTMAPMAN.cust_langs[lang] = json.load(f)
			#TEXTMAPMAN.langs[lang]["LANGUAGE"]=lang
			#print(TEXTMAPMAN.langs[lang])
	else:
		print("The textmap for language "+lang+" does not exist. If this is the first run, ignore this message.")
			

class DatabaseManager:
	def __init__(self,chapterDatabase:dict,characterDatabase:dict) -> None:
		#print(database.keys())
		self.chapterDatabase=chapterDatabase
		self.story = chapterDatabase['story']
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
				if name in self.reverseNameMapping[TEXTMAPMAN.columns[i]]:
					self.reverseNameMapping[TEXTMAPMAN.columns[i]][name].append(realSpeakerNum)
				else:
					self.reverseNameMapping[TEXTMAPMAN.columns[i]][name]=[realSpeakerNum]


#database:dict = {}
with open('../chapterDatabase.json','r') as f:
	with open('../database.json','r') as ff:
	#database = json.load(f)
		DATABASEMAN = DatabaseManager(json.load(f),json.load(ff))


def write_database():
	for lang in TEXTMAPMAN.cust_langs.keys():
		if len(TEXTMAPMAN.cust_langs[lang])==0:
			continue
		fName ="TextMap_retranslated_"+lang+".json"
		with open(fName,'wb') as f:
			#print(TEXTMAPMAN.langs[lang])
			f.write(json.dumps(TEXTMAPMAN.cust_langs[lang], sort_keys=False, separators=(',', ': '), indent='\t', ensure_ascii=False).encode('utf8'))
	print("Wrote database.")

if os.path.exists("WeaponDataV3.tsv"):
	WeaponDataV3 = LoadWeaponDataV3()
else:
	print("No weapon data file, weapon commands will be unavailable.")


### INIT SERVERS!

intents = discord.Intents.default()
intents.members = False

bot = commands.Bot(command_prefix="?", description="none", intents=intents)

quartServer = Quart(__name__)
quartServer = cors(quartServer, allow_origin="*")

@quartServer.route("/", methods=['GET'])
async def defaultGet():
	return b"<html>No language was specificed, please append /en_re or /pt after the URL query to get the translation.</html>",400

@quartServer.route("/<lang>", methods=['GET'])
async def getTranslation(lang):
	if lang not in TEXTMAPMAN.cust_langs:
		return b"<html>Invalid language key. Only /en_re and /pt are available.</html>",400
	return json.dumps(TEXTMAPMAN.cust_langs[lang],ensure_ascii=False).encode()

@quartServer.route("/",methods=["POST"])
async def handleFilePost():
	newData = await request.get_data()
	#print(newData)
	if len(newData) == 0:
		return b'Invalid client submission.',400
	try:
		newTextMap:Dict[str,str] = json.loads(newData)
	except:
		return b'Invalid client submission.',400

	botMessage = ""
	keysAdded = 0
	keysChanged = 0
	API_KEY:bool = False
	lang="en_re"

	# .pop will remove the key and return it or return "" if not present
	API_KEY = (newTextMap.pop("API_KEY","") == config['override_password'])
	if config['override_password']=="_":
		API_KEY=True

	if "LANGUAGE" in newTextMap:
		if newTextMap["LANGUAGE"] not in TEXTMAPMAN.cust_langs:
			return b'Nice try, but your language key is invalid.',400
		lang=newTextMap["LANGUAGE"]
		#Delete key
		newTextMap.pop("LANGUAGE")
	else:
		return b'Your textmap is missing the LANGUAGE key, redownload it!',400
	
	#Discard this for now
	newTextMap.pop("TIMESTAMP_DL",0)
	tsCheck = newTextMap.pop("TIMESTAMP_UL",0)
	if tsCheck == 0:
		return b'Timestamp missing from upload. Cannot accept changes. (Try refreshing the page then downloading the latest translation)',400
	print("Got a submission with timestamp "+str(tsCheck))

	for fakeKey in newTextMap:
		if newTextMap[fakeKey].strip() == "":
			continue

		k = int(fakeKey)
		newText:str = newTextMap[fakeKey].strip().replace("\n","//n") #We should be removing junk like trailing '\n's.

		if k not in TEXTMAPMAN.full:
			#print(type(k))
			return bytes('Invalid key '+str(k)+' in client submission. TextMap_aio.tsv may be out of date. Contact site owner.',"utf-8"),400
		elif fakeKey not in TEXTMAPMAN.cust_langs[lang]:
			TEXTMAPMAN.setNewKey(lang,fakeKey,newText)
			
			origLang = TEXTMAPMAN.getOrigLang(lang)
			botMessage+= "\n["+fakeKey+"][NEW] \""+str(TEXTMAPMAN.full[k][origLang])+"\" => \""+newText+"\""
			print("["+fakeKey+"]"+bcolors.OKBLUE+"[NEW] "+bcolors.ENDC+str(TEXTMAPMAN.full[k][origLang])+" -> "+newText)
			keysAdded+=1
		elif fakeKey in TEXTMAPMAN.cust_langs[lang] and TEXTMAPMAN.cust_langs[lang][fakeKey] == newText: #Same as old key, ignore it
			pass
		else: #If already exists in the text map
			if API_KEY:
				botMessage += "\n["+fakeKey+"][UPD]: \""+TEXTMAPMAN.cust_langs[lang][fakeKey]+"\" => \""+newText+"\""
				print("["+fakeKey+"]"+bcolors.OKGREEN+"[UPD]"+bcolors.ENDC+": `"+TEXTMAPMAN.cust_langs[lang][fakeKey]+"` -> `"+newText+"`")
				TEXTMAPMAN.setNewKey(lang,fakeKey,newText)
			else:
				botMessage += "\n["+fakeKey+"] No API key, can't approve change: \""+TEXTMAPMAN.cust_langs[lang][fakeKey]+"\" => \""+newText+"\""
			keysChanged+=1
	try:
		if botMessage != "":
			#print(botMessage)
			message_channel = bot.get_channel(discordChannel)
			if len(botMessage) > 2000:
				messagesToUpload = botMessage.split("\n")
				halfWay = int(len(messagesToUpload)/2)
				await message_channel.send("\n".join(messagesToUpload[:halfWay])+"```")
				await message_channel.send("```"+"\n".join(messagesToUpload[halfWay:]))
			else:
				await message_channel.send("```ini\n"+botMessage+"```")
	except:
		pass
	
	if keysAdded==0 and keysChanged==0:
		return b'There have been no keys added or changed, your submission was discarded.',200
	elif keysChanged >0 and API_KEY==False:
		if keysAdded==0:
			return ('No new lines added. You do not have an API key, so you cannot update existing translations and can only submit new ones. Please get one from Foxgirl or Hoyostans.').encode("utf-8"), 401
		else:
			return ('Success. Added '+str(keysAdded)+' lines. You do not have an API key, so you cannot update existing translations. Please get one from Foxgirl or Hoyostans.').encode("utf-8"), 200
	return ('Success. Added '+str(keysAdded)+' lines, updated '+str(keysChanged)+' lines. ').encode('utf-8'), 200
	

@quartServer.after_request
def after_request(response):
	response.headers['Access-Control-Allow-Origin'] = "*"
	response.headers['Content-Type']="application/json;charset=UTF-8"
	return response


@bot.slash_command()
async def save_database(ctx):
	if ctx.channel_id not in discordChannels:
		await ctx.send_response(content="This command is not available here.",ephemeral=True)
		return
	write_database()
	await ctx.respond(f"Saved the database.")

@bot.slash_command(guild_only=True)
@discord.option(
	"lang",
	str,
	description="Language to overwrite",
	choices=["en_re","pt","en_abridged"],
	#default="en_re",
	required=True
)
@discord.option(
	"key",
	int,
	required=True
)
@discord.option(
	"new_text",
	str,
	required=True
)
async def override_key(ctx, 
	lang:str,
	key: int,
	new_text:str
	):
	if ctx.channel_id not in discordChannels:
		await ctx.send_response(content="This command is not available here.",ephemeral=True)
		return
	elif key not in TEXTMAPMAN.full:
		await ctx.respond("This key does not exist in the database.")
		return
	TextMap_cust = TEXTMAPMAN.cust_langs[lang]
	fakeKey = str(key)
	if fakeKey in TextMap_cust:
		msg = "Updated retranslated text:\n"
		msg +="`["+fakeKey+"] "+TextMap_cust[fakeKey]+" => "+new_text+"`\n"
		TEXTMAPMAN.setNewKey(lang,fakeKey,new_text)
		msg += TEXTMAPMAN.formatLangMessage(TEXTMAPMAN.getKey(key))
		await ctx.respond(msg)
	else:
		msg = "Added new translation for language "+lang+":\n"
		TEXTMAPMAN.setNewKey(lang,str(key),new_text)
		msg +="```ini\n["+str(key)+"] "+str(TEXTMAPMAN.full[key][TEXTMAPMAN.getOrigLang(lang)])+" => "+new_text+"```\n"
		msg += TEXTMAPMAN.formatLangMessage(TEXTMAPMAN.getKey(key))
		await ctx.respond(msg)

@bot.slash_command(guild_only=True)
@discord.option(
	"lang",
	str,
	description="Language for deletion",
	choices=["en_re","pt","en_abridged"],
	#default="en_re",
	required=True
)
@discord.option(
	"key",
	int,
	required=True
)
async def delete_key(ctx, 
	lang:str,
	key:int
	):
	if ctx.channel_id not in discordChannels:
		await ctx.send_response(content="This command is not available here.",ephemeral=True)
		return

	TextMap = TEXTMAPMAN.cust_langs[lang]
	fakeKey = str(key)
	if fakeKey in TextMap:
		TextMap.pop(fakeKey)
		#TEXTMAPMAN.full[key][TEXTMAPMAN.columns[]]="XXX"
		await ctx.respond("Deleted "+fakeKey+" from database.")
	else:
		await ctx.respond("This key wasn't found in the database.")


#IT'S MEANT TO BE A STRUCT NOT A CLASS OK
class SearchResult():
	def __init__(self,textID:int,match:str,partNum:int):
		self.textID:int=textID
		self.match:str = match
		self.partNum:int = partNum


@bot.slash_command()
@discord.option(
	"search",
	str,
	description="The search term, duh."
)
@discord.option(
	"lang",
	str,
	description="Language to search for. Not all languages have values.",
	choices=TEXTMAPMAN.columns,
	default="en"
)
@discord.option(
	"limit",
	int,
	description="How many results to find before giving up.",
	min_value=1, max_value=15, default=10
)
@discord.option(
	"fuzzy",
	bool,
	description="Whether to search exactly or roughly. The search is case insensitive no matter what.",
	default=False
)
async def search_text(ctx:discord.ApplicationContext,  
	search:str,
	lang: str,
	limit: int,
	fuzzy: bool
	):
	"""Search for text within all indexed cutscenes. If there are no results, try /search_textmap instead."""
	resp:discord.Interaction = await ctx.respond("Please wait... (Discord is garbage and slash commands must respond within 3 seconds)") #type: ignore
	col = TEXTMAPMAN.getLangColumn(lang)+2 #0 is command name, 1 is always key, so add 2.
	print("Searching for \""+search+"\" in column "+str(col))

	messagesFound:Dict[str,SearchResult]={}

	searchLower = search.lower()
	for fileName in DATABASEMAN.routing.keys():
		if not os.path.exists('../avgtxt/'+fileName):
			continue
		with open('../avgtxt/'+fileName,'r') as f:
			#print("Opened "+fileName)
			chapterFull:Dict[str,List] = json.load(f)
			foundAlready=False
			for partNum,structuredLines in chapterFull.items():
				for cmnd in structuredLines:
					if cmnd[0]=="msg" and len(cmnd)>col and cmnd[col]!=None:
						txt:str = str(cmnd[col]).lower()
						if searchLower in txt:
							messagesFound[fileName]=SearchResult(cmnd[1],cmnd[col],int(partNum))
							foundAlready=True
							break
				if foundAlready:
					break
		if len(messagesFound) >= limit:
			break
		
	#message_channel = ctx.channel
	try:
		if len(messagesFound) > 0:
			msg = "Searched for \""+searchLower+"\" in all files:"
			for m in messagesFound:
				msg+="\n"+SITE_URL+"/#"+DATABASEMAN.routing[m] +" - Part ID "+str(messagesFound[m].partNum)+" - \""+messagesFound[m].match+"\"\n"
				routing = DATABASEMAN.routing[m].split("-")
				routing[1]=int(routing[1])
				routing[2]=int(routing[2])
				print(routing)
				msg+=routing[0]+" section > "
				msg+=DATABASEMAN.story[routing[0]][routing[1]]['name'] + " > "
				msg+=DATABASEMAN.story[routing[0]][routing[1]]['episodes'][routing[2]]['name']
				msg+='\n'
			if len(messagesFound)==limit:
				msg+="\nFound enough messages to give up early. If you would like to deepen your search, try with an increased limit."
			if len(msg) > 2000:
				msg = "There are too many search results to display!!! I will only print the links. Please narrow your search term!"
				for m in messagesFound:
					msg+="\n"+SITE_URL+"/#"+DATABASEMAN.routing[m] +" - Part ID "+str(messagesFound[m].partNum)+" - \""+messagesFound[m].match+"\""
				await resp.edit_original_response(content=msg)
			else:
				await resp.edit_original_response(content=msg)
				#await ctx.respond(msg)
		else:
			await resp.edit_original_response(content="Nothing found!!! Try a different search.")
			#await ctx.respond("Nothing found!!! Try a different search.")
	except Exception as e:
		await resp.edit_original_response(content="Something broke lmao\n\n"+traceback.format_exc())


async def get_names(ctx: discord.AutocompleteContext)->list:
	lang = ctx.options['lang'].lower()
	l = list(DATABASEMAN.reverseNameMapping[lang].keys())
	
	name = ctx.options['name']
	if name == '':
		return l
	else:
		#print("Filtering list... Checking "+name.lower())
		filtered = [x for x in l if x.lower().startswith(name.lower())]
		#print("Got "+str(filtered))
		return filtered
	
@bot.slash_command()
@discord.option(
	"lang",
	str,
	description="Change the language of the names listed in the dropdown.",
	choices=['en','cn','jp']
)
@discord.option(
	"name",
	str,
	description="The name to search for. Names are language-agnostic, it is searched by ID",
	autocomplete=get_names
)
@discord.option(
	"limit",
	int,
	description="How many results to find before giving up.",
	min_value=1, max_value=10, default=5
)
async def search_names(ctx,  
	lang:str,
	name: str,
	limit: int
	):
	"""Search for text within all indexed cutscenes. If there are no results, try /search_textmap instead."""
	#await ctx.respond("Please wait... (Discord is garbage and slash commands must respond within 3 seconds)")
	
	nameID:List[int] = DATABASEMAN.reverseNameMapping[lang][name]
	print("Searching for "+name+"... IDs are "+str(nameID))

	#messagesFound:Dict[str,SearchResult]={}
	namesFound:List = []

	for fileName in DATABASEMAN.routing.keys():
		with open('../avgtxt/'+fileName,'r') as f:
			#print("Opened "+fileName)
			chapterFull:Dict[str,List] = json.load(f)
			foundAlready=False
			for partNum,structuredLines in chapterFull.items():
				for cmnd in structuredLines:
					if cmnd[0]=="speaker" and cmnd[1] in nameID:
						namesFound.append(fileName)
						foundAlready=True
						break
				if foundAlready:
					break
		if len(namesFound) >= limit:
			break
	
	#message_channel = bot.get_channel(discordChannel)
	if len(namesFound) > 0:
		msg = "Searched for \""+name+"\":"
		for m in namesFound:
			msg+="\n"+SITE_URL+"/#"+DATABASEMAN.routing[m]
		if len(namesFound)==limit:
			msg+="\n\nFound enough messages to give up early. If you would like to deepen your search, try with an increased limit."
		#await message_channel.send(msg) #type:ignore
		await ctx.respond(msg)
	else:
		#await message_channel.send("Nothing found!!! Try a different search.") #type:ignore
		await ctx.respond("Nothing found!!! Try a different search.")

@bot.slash_command()
@discord.option(
	"search",
	str,
	description="The search term, duh."
)
@discord.option(
	"lang",
	str,
	description="Language to search for",
	choices=TEXTMAPMAN.columns,
	default="en"
)
@discord.option(
	"fuzzy",
	bool,
	description="Whether to search exactly or roughly. The search is case insensitive no matter what.",
	default=False
)
async def search_textmap(ctx,  
	search:str,
	lang: str,
	fuzzy: bool
	):
	"""Search for text within GGZ's TextMap."""
	resp:discord.Interaction = await ctx.respond("Please wait...")
	print("Searching for "+search)
	col = TEXTMAPMAN.getLangColumn(lang)
	tmp_en = {k:TEXTMAPMAN.full[k][col] for k in TEXTMAPMAN.full}
	res = process.extract(search, tmp_en, limit=3)
	print("Got result!")
	print(res)
	msg = "Results:"
	numLength = 0
	for r in res:
		numLength=max(int(math.log10(r[2]))+1,numLength)
	#print(numLength)
	for r in res:
		#msg+="\n"+str(r[2])+" "+r[0]
		#msg += "\n"+"%"+str(numLength)+'s'
		msg += ("\n`{:<"+str(numLength)+"}` ").format(r[2])+r[0]
	await resp.edit_original_response(content=msg)


@quartServer.route("/get_key",methods=["GET"])
async def get_key_http():
	type  = request.args.get('type','html')
	return


@bot.slash_command()
async def get_key(ctx,
	key:int
	
	):
	keys = TEXTMAPMAN.getKey(key)
	if not keys:
		await ctx.respond("This key does not exist in the database.")
		return

	msg = "All text for key "+str(key)+":\n"+TEXTMAPMAN.formatLangMessage(keys)
	await ctx.respond(msg)

def display_weapon(weaponData:WeaponDataV3Dict,lang:str) -> str:
	displayTitle = TEXTMAPMAN.getFirstValidLanguageText(weaponData['DisplayTitle'],lang)
	msg = f"**No.{weaponData['DisplayNumber']} - {displayTitle} - "+ "★"*weaponData['Rarity']+"**"
	msg += f"\nhttp://static.image.mihoyo.com/hsod2_webview/images/broadcast_top/equip_icon/png/{weaponData['DisplayImage']:03}.png"

	#for k in {'Load':"Cost","Max Level":"MaxLv","Max HP":}
	msg += f"\nLoad: {weaponData['Cost']}"
	msg += f"\nMax Level: {weaponData['MaxLv']}"
	msg += f"\nHP: ???"
	msg += f"\nAmmo: {weaponData['AmmoBase']}"
	msg += f"\nDuration: {weaponData['CountDownTime']+weaponData['CountDownTimeAdd']}"
	msg += f"\nSimaltaneous Deploy Limit: {weaponData['LimitedNumber']}"
	#msg += f"\nMax HP: {weaponData['']}"

	if weaponData['DisplayDescription']!=0:
		displayDesc = TEXTMAPMAN.getFirstValidLanguageText(weaponData['DisplayDescription'],lang)
		msg+="\n*"+displayDesc.replace("#n","")+"*"
	
	return msg

@bot.slash_command()
@discord.option(
	"language",
	str,
	description="Language to display the results in.",
	choices=TEXTMAPMAN.columns,
	default="en"
)
@discord.option(
	"weapon_no",
	int,
	description="Weapon ID to search for. (Need ID or name, pick one)",
	required=False
)
@discord.option(
	"weapon_name",
	int,
	description="Weapon name to search for. (Need ID or name, pick one)",
	required=False
)
async def get_weapon(ctx,  
	lang: str,
	weapon_num:int,
	weapon_name:str,
	):
	print(f"Handling query {lang}, {weapon_num},{weapon_name}")
	if weapon_num == None and weapon_name == None:
		await ctx.respond("You didn't provide a weapon number or a name. Genius.")
		return
	elif lang not in TEXTMAPMAN.columns:
		await ctx.respond("What the fuck?")
		return
	elif weapon_num:
		for weapon in WeaponDataV3:
			if weapon['DisplayNumber']==weapon_num:
				await ctx.respond(display_weapon(weapon,lang))
				return
		await ctx.respond("There is no weapon with that number.")
	elif weapon_name:
		weapons:List[int]=[]
		for weapon in WeaponDataV3:
			if weapon['DisplayTitle']==weapon_name:
				await ctx.respond(display_weapon(weapon,lang))
				return
				#weapons.append(weapon["DisplayNumber"])
		# "Use the buttons to switch between weapon upgrades."

async def get_chapters(ctx: discord.AutocompleteContext)->list:
	section = ctx.options['section']
	if section=="Retrospective":
		retro = DATABASEMAN.chapterDatabase['story']['main'][1]['episodes']
		l = list([e['name'] for e in retro])
		return l
	elif section=="Fire Moth":
		fire_moth = DATABASEMAN.chapterDatabase['story']['side']
		l = list([e['name'] for e in fire_moth])
		l.append("All Chapters")
		return l
	#print("No match for section "+section)
	return ['N/A (No chapters)']

async def get_chapter_parts(ctx: discord.AutocompleteContext)->list:
	section = ctx.options['section']
	if section=="Fire Moth":
		fire_moth = DATABASEMAN.chapterDatabase['story']['side']
		for ch in fire_moth:
			if ctx.options['chapter']==ch['name']:
				return [ep['name'] for ep in ch['episodes']]


	return ["N/A (Section does not have parts)"]

@bot.slash_command()
@discord.option(
	"section",
	str,
	description="Which main story section to check",
	choices=["Retrospective","Fire Moth","Reborn","Legacy","Era ZERO"],
	required=True
)
@discord.option(
	"chapter",
	str,
	description="The chapter to check, by name",
	autocomplete=get_chapters
)
#@discord.option(
#	"part",
#	str,
#	description="chapter part, if applicable",
#	autocomplete=get_chapter_parts,
#	required=False
#)
@discord.option(
	"language",
	str,
	description="retranslated language to check",
	choices=list(TEXTMAPMAN.cust_langs.keys()),
	default="en_re"
)
async def coverage(ctx,
	section:str,
	chapter:str,
	#part:str,
	language:str
	):
	if section=="Retrospective":
		resp = await ctx.respond("a")
	elif section =="Fire Moth":
		resp = await ctx.respond("Please wait...")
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
				msg+="```\n"
				msg+= f"Total coverage: {all_part_translated/all_part_total*100:2.2f}% ({all_part_translated}/{all_part_total})"
				if only_main_part_translated != all_part_translated:
					msg+= f"\nMain parts coverage: {only_main_part_translated/only_main_part_total*100:2.2f}% ({only_main_part_translated}/{only_main_part_total})"
				await resp.edit_original_response(content=msg)
				return
	else:
		await ctx.respond("Not implemented yet, sorry...")

### START SERVERS!!!

firstRun = True

@tasks.loop(minutes=int(config['autosave_timer']))  # every 30 minutes
async def job():
	global firstRun
	if firstRun==True:
		firstRun=False
		print("Ignoring first run.")
		return
	try:
		write_database()
	except Exception as e:
		print("Failed to write database....")
		traceback.print_exc()
		#print(e)
	
@bot.event
async def on_ready():
	print("The bot is ready!")
	#print(str(client.user.id))
	#https://discordapp.com/oauth2/authorize?client_id=351447700064960522&scope=bot&permissions=0
	#Send Messages, Manage Messages, Embed Links, and Add Reactions is required for optimal use.
	#https://discord.com/api/oauth2/authorize?client_id=675916321594015746&permissions=18432&scope=bot%20applications.commands
	print("Add me with https://discord.com/oauth2/authorize?client_id="+str(bot.user.id)+ "&permissions=18432&scope=bot%20applications.commands")
	#await client.change_presence(status=discord.Status.online, activity=discord.Game(serverCount()))

bot.loop.create_task(quartServer.run_task('0.0.0.0',port=18880))
job.start()
bot.run(config['discord_token'])
