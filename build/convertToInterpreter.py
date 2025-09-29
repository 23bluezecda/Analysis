#!/usr/bin/env python3
from cgitb import text
import json as JSON
import sys
import os

from typing import Dict,List,Any, Union, Literal, Tuple, TypedDict
from typing_extensions import NotRequired
import xml.etree.ElementTree as ET
from enum import Enum, IntEnum
import utils
from utils import printWarn, printError, printOK, TEXTMAP_COLUMNS

EXPORT_LIBRARY = True
EXPORT_FIRE_MOTH = True
EXPORT_DLC2 = True
EXPORT_PARTNERS = True #Probably never need to do this since the file will never change
EXPORT_EXTDATA=True

"""
DialogueID	Type	UnLockLevelID	DialogueText	Repeatable	ChoiceID	RoleID	RoleStorySide	faceid	RoleMotion	isMotionFirst	RoleDelay	ItemShowCaseID	CGID	BGID	EffectID	isEffectFirst	EffectDelay	EffectDuration	SoundID	SoundDelay	SoundDuration	BGMID
1	0	0	TEXT30001	0	0	0	0	0	0	0	0	0	0	0	0	0	0	0	0	0	0	0

DialogueID = Seems to be used for story purposes, first stage is 2, second stage is 3, etc
Type = Unknown.
UnLockLevelID = Unkown.
DialogueText = Key to look up in TextMap.tsv
Repeatable = Unknown boolean
ChoiceID = Unknown
RoleID= ID to look up in StoryFigueSettingData.tsv
RoleStorySide = 0 for left, 1 for right
faceid = unknown
RoleMotion = unknown, probably an ID for an animation to apply to portraits.
isMotionFirst = Unknown, also it can be 2?
CGID = points to a PNG file
BGID = points to a PNG file
"""

def getLastCommandOf(commandsList:list,opcode:str)->Union[None,List[Any]]:
	"""Given a list of opcodes and the type to search, return the last opcode of the type specified."""
	for i in range(len(commandsList)-1,-1,-1):
		if commandsList[i][0]==opcode:
			return commandsList[i]
		#else:
		#	print(commandsList[i][0]+" != "+t)
	return None
	
#lol
def getOpp(i:Literal[1,2]):
	return 2 if i==1 else 1

EMPTY_PORTRAIT = [-1,0,False]
PORTRAIT_BLACKLIST = [0,802,803,804,805] #Portraits without an image

def getStoryTSV(fileName:str)->Tuple[Dict[int,List[str]],Dict[str,int]]:
	"""Converts a story TSV into a dict of lists, with the dict being indexed by the part ID. Lines not starting with a number will be ignored.
	
	The second returned item is the column mapping as a reverse dict, ex.
	{"BGMID":23, "StoryID":1}

	After conversion the TSV looks something like this:
	{
		1:[
			[TEXT10000,aaa,bbbb],
			[TEXT123131223, ccccc dddddd]
		],
		2:[
			...
		],
		...
	}

	"""
	with open(os.path.join("GameData",fileName),'r') as storyData:
		#storyData.readline()
		lastPart = -1
		unconvertedData = {}

		colMap = {}
		columnMappings=storyData.readline().strip().split("\t")
		for i in range(len(columnMappings)):
			colMap[columnMappings[i]]=i
		
		while True:
			l = storyData.readline()
			if not l.strip():
				print("Hit the end at part "+str(lastPart))
				break
			StoryTextV2 = l.split("\t")
			if not utils.RepresentsInt(StoryTextV2[0]):
				print("Ignoring bad line "+str(StoryTextV2))
				continue
			curPart = int(StoryTextV2[0])
			if curPart not in unconvertedData:
				unconvertedData[curPart] = [StoryTextV2]
			else:
				unconvertedData[curPart].append(StoryTextV2)
			lastPart=curPart
	return unconvertedData, colMap


print("Plz wait, loading all text!")
textMap:Dict[int,List[Any]] = utils.load_textmap(False,True,False)
		
print("Now loading portrait information....")
from BuildSpeakerPortraitDatabase import loadStoryFigureSettingData, StoryFigureSettingDataStruct

storyFigueSettingData:Dict[int,StoryFigureSettingDataStruct] = loadStoryFigureSettingData(os.path.join("GameData","StoryFigueSettingData.tsv"))
print("done.")


sfxDB = ["_"] #It's 1-indexed because mihoyo is dumb (Maybe it saves memory)
x = ET.parse(os.path.join("GameData","SoundbanksInfo.xml"))
for sndbnk in x.getroot().find("SoundBanks").iter("SoundBank"): #type: ignore
	if sndbnk.attrib["Id"]=="3912265859":
		for e in sndbnk.find("IncludedEvents").iter("Event"): #type: ignore
			sfxDB.append("_".join(e.attrib['Name'].split("_")[3:])) #Because why have an xml file that makes sense right
		break
sfxDB.pop(40) #DLC_CH01_EV25_RunToMe is in the wrong place. the xml isn't fully understood, so just re-insert it somewhere else for now...
sfxDB.insert(48,"DLC_CH01_EV25_RunToMe")
#sfxDB.insert(41,"")
print(sfxDB)
#sys.exit(-1)
#commandsList = []

backgroundRemapData:Dict[str,str] = {}
#alreadyRemap = set()
with open("CGRemap.tsv") as f:
	for l in f.readlines():
		l = l.strip()
		if not l:
			continue
		splits = l.split("\t")
		backgroundRemapData[splits[0]] = splits[1]
		#alreadyRemap.add(splits[1])
del l
del splits


#You'd think these would never be needed but it turns out the library playback and story playback are different
unconvertedLines_Main,colMap_Main = getStoryTSV('StoryMainData.tsv')

unconvertedLines_Sub,colMap_sub = getStoryTSV('StorySubData.tsv')
unconvertedLines_Ext,colMap_Ext = getStoryTSV('StoryExtData.tsv')
unconvertedLines_Inside,colMap_Inside = getStoryTSV('StoryInsideData.tsv')
unconvertedLines_Kyusyo,colMap_Kyusyo = getStoryTSV('KyusyoStoryData.tsv')
unconvertedLines_DLC2,colMap_DLC2 = getStoryTSV('DLCStoryData.tsv')
unconvertedLines_SDataV2,colMap_SDataV2 = getStoryTSV("StoryDataV2.tsv")

#sys.exit(0)

class StoryDataType(Enum):
	V1 = 0				  # Kyusyo, Era Zero, ExtData
	PlaybackStoryData = 1 # Playback
	PartnerStoryData = 2  # VERY OLD partner story data
	V2 = 3 		  # StoryV2

class EffectID:
	SHAKESCREEN=1
	FADETOBLACK=6
	VIDEO=101 #Takes video specified in CGID

class StoryDataStruct():
	"""Convert a StoryData list into a struct.
		_type: If 0 (default), column 3 is the text.
		If 1, column 1 is the text.
	"""
	def __init__(self, StoryTextV2:List[str], _type:StoryDataType=StoryDataType.V1, colMap:Union[Dict[str,int],None]=None):

		#self.DialogueID = int(l[0])
		if _type == StoryDataType.PlaybackStoryData: #PlaybackStoryData
			if utils.RepresentsInt(StoryTextV2[1]):
				self.text = int(StoryTextV2[1])
			else:
				print("Unimplemented opcode! "+StoryTextV2[1]+" is not an integer.")
				print(StoryTextV2)
				self.text = -1
			self.RoleID = int(StoryTextV2[2])
			self.PortraitPosition:Literal[1,2] = 2 if (StoryTextV2[3]=="1") else 1
			self.RoleFace = int(StoryTextV2[4])
			#self.RoleMotion = int(StoryTextV2[5])
			#self.isMotionFirst = StoryTextV2[6] == "1"
			self.CGID = StoryTextV2[9]
			self.BGID = StoryTextV2[10]
			#self.BGMID=int(StoryTextV2[15])
			self.ChoiceID=0
		elif _type == StoryDataType.PartnerStoryData: #PartnerStoryData

			# self.text=int(StoryTextV2[2][4:])
			# self.RoleID=int(StoryTextV2[1])
			# self.RoleFace=int(StoryTextV2[3])

			# self.CGID=''
			# self.BGID=''
			# #This does nothing, type 2 only ever has two portraits and they're always defined
			# self.PortraitPosition=1
			pass
		elif _type == StoryDataType.V2: #StoryDataV2
			if utils.RepresentsInt(StoryTextV2[3]):
				self.text = int(StoryTextV2[3])
			elif utils.RepresentsInt(StoryTextV2[3][4:]):
				self.text = int(StoryTextV2[3][4:])
			else:
				print("Unimplemented opcode! "+StoryTextV2[3])
				self.unknownOpCode=StoryTextV2[3]
				self.text=-1
			
			self.RoleID = int(StoryTextV2[5])
			self.RoleFace=int(StoryTextV2[6])
			
			self.PortraitPosition:Literal[1,2]=2 if (StoryTextV2[7]=="1") else 1 #Determines which portrait to highlight in this text
			
			if colMap:
				self.ChoiceID:int = int(StoryTextV2[colMap['ChoiceID']])
			#print(colMap)
				effects = StoryTextV2[colMap['EffectID']]
				if ";" in effects:
					self.EffectID=[int(e) for e in effects.split(";")]
				else:
					self.EffectID=[int(effects)]
				self.BGMID=int(StoryTextV2[colMap['BGMID']])
				self.SoundID=int(StoryTextV2[colMap['SoundID']])
				self.CGID = StoryTextV2[colMap['CGID']]
				self.BGID = StoryTextV2[colMap['BGID']]

		else: #Type 0, kyusyo, era zero, extdata, etc uses this one
			#DialogueID	Type	UnLockLevelID	DialogueText	Repeatable	ChoiceID	RoleID	RoleStorySide	face	RoleMotion	isMotionFirst	RoleDelay	ItemShowCaseID	CGID	BGID	EffectID	isEffectFirst	EffectDelay	EffectDuration	SoundID	SoundDelay	SoundDuration	BGMID

			if len(StoryTextV2[3]) > 4:
				if utils.RepresentsInt(StoryTextV2[3]):
					self.text = int(StoryTextV2[3])
				elif utils.RepresentsInt(StoryTextV2[3][4:]):
					self.text = int(StoryTextV2[3][4:])
				else:
					print("Unimplemented opcode! "+StoryTextV2[3])
					self.unknownOpCode=StoryTextV2[3]
					self.text=-1
			elif StoryTextV2[3]=="0": #When there's no text to display.
				self.text=-1
			else:
				printWarn("Unimplemented opcode! Text length is missing TEXT "+StoryTextV2[3])
				print(StoryTextV2)
				self.text=-1
			self.ChoiceID:int = int(StoryTextV2[5])
			self.RoleID = int(StoryTextV2[6])
			self.PortraitPosition:Literal[1,2]=2 if (StoryTextV2[7]=="1") else 1 #Determines which portrait to highlight in this text
			self.RoleFace=int(StoryTextV2[8])
			self.CGID=StoryTextV2[13]
			self.BGID = StoryTextV2[14]
		if colMap:
			#print(colMap)
			effects = StoryTextV2[colMap['EffectID']]
			if ";" in effects:
				self.EffectID=[int(e) for e in effects.split(";")]
			else:
				self.EffectID=[int(effects)]
			self.BGMID=int(StoryTextV2[colMap['BGMID']])
			self.SoundID=int(StoryTextV2[colMap['SoundID']])
		else:
			self.SoundID=0

	
		if self.BGID=="0":
			self.BGID="black"



class StoryChoiceData():
	"""A struct containing choice data.

	Attributes:
		ChoiceText:List[List[Any]]
		ChoiceStory:List[int]
		MergedStory:int
	"""
	def __init__(self,info,newFormat:bool=False) -> None:

		self.ChoiceText:List[List[Any]] = []
		'''List of lists containing the choices and text'''
		self.ChoiceStory:List[int] = []
		'''List of choice destinations, ex [1,2,3] for three destinations leading to scenes with IDs 1, 2, 3'''
		self.MergedStory:int = 0
		'''If the choice destination should jump to another part after finishing. 0 if no destination.'''

		if newFormat:
			for c in info[2].split(";"):
				self.ChoiceText.append([int(c)]+textMap[int(c)])
			self.ChoiceStory = [int(c) for c in info[4].split(";")]
			self.MergedStory = int(info[5])
		else:
			#Only used once, so it doesn't really matter
			#self.ChoiceTitle = textMap[int(info[1])]
			self.ChoiceText = [
				[int(info[2])]+textMap[int(info[2])],
				[int(info[3])]+textMap[int(info[3])]
			]
			self.ChoiceStory = [
				int(info[4]), int(info[5])
			]
			self.MergedStory = int(info[6])

	#@staticmethod
#def doesThisPartNumberHaveADestination(choiceDatas:Dict[Any,StoryChoiceData]):
	


#Hueristic to skip parts that exist in the playback archive
allUsedLinesSoFar = []

def convertPart(section:dict,partNumber:int,colMap:Dict[str,int],_type:StoryDataType=StoryDataType.V1,choiceDatas:Union[Dict[int,StoryChoiceData],None]=None)->List[List[Any]]:
	"""Given a dict containing all the unconverted lines and the part to convert, return a list of structured opcodes."""
	commandsList = []
	if partNumber not in section:
		printError("ID "+str(partNumber)+" does not exist in this file!!!!")
		return commandsList
	linesToConvert = section[partNumber]

	lastBGM:int=0
	for UnConvStoryTextV2 in linesToConvert:
		StoryTextV2 = StoryDataStruct(UnConvStoryTextV2,_type,colMap)
		
		if StoryTextV2.BGMID != lastBGM:
			if StoryTextV2.BGMID==0 or StoryTextV2.BGMID==161: #WHY IS 161 ANOTHER STOP COMMAND
				commandsList.append(["stopBGM"])
			else:
				commandsList.append(["bgm",StoryTextV2.BGMID])
			lastBGM=StoryTextV2.BGMID

		#So GGZ didn't support centered portraits until really late
		#[portrait,variant,shouldDim]
		
		lastCmd = getLastCommandOf(commandsList,'portraits')
		if not lastCmd:
			#print("No last cmd")
			newCmd=['portraits',EMPTY_PORTRAIT,EMPTY_PORTRAIT]
		else:
			#print(lastCmd)
			newCmd = ['portraits',lastCmd[1].copy(),lastCmd[2].copy()]
			
		#If opposite side exists, dim it
		if newCmd[getOpp(StoryTextV2.PortraitPosition)][0]!='':
			newCmd[getOpp(StoryTextV2.PortraitPosition)][2]=True
		#
		if StoryTextV2.RoleID in PORTRAIT_BLACKLIST: 
			newCmd[StoryTextV2.PortraitPosition]=EMPTY_PORTRAIT
			# Ok but we still have to set the speaker!!
			pInfo = storyFigueSettingData[StoryTextV2.RoleID] 
			lastSpeakerName = getLastCommandOf(commandsList,'speaker')
			if not lastSpeakerName or lastSpeakerName[1] != pInfo.SpeakerName:
				commandsList.append(['speaker', pInfo.SpeakerName ])

		elif StoryTextV2.RoleID < 0:
			#print("Ignoring unknown RoleID: "+str(RoleID))
			pass
		else:
			if StoryTextV2.RoleID in storyFigueSettingData:
				pInfo = storyFigueSettingData[StoryTextV2.RoleID]
				#RoleFace 1 is identical to 0, but the story portrait database generator handles this anyways
				newCmd[StoryTextV2.PortraitPosition]=[StoryTextV2.RoleID,StoryTextV2.RoleFace,False]
				lastSpeakerName = getLastCommandOf(commandsList,'speaker')
				if not lastSpeakerName or lastSpeakerName[1] != pInfo.SpeakerName:
					commandsList.append(['speaker', pInfo.SpeakerName ])
			else:
				printWarn("ID "+str(StoryTextV2.RoleID)+" does not exist in portrait/name DB")
				commandsList.append(['speaker', str(StoryTextV2.RoleID)+" (Update portrait DB!!)" ])
			
		if StoryTextV2.CGID != "0":
			if StoryTextV2.EffectID[0]==EffectID.VIDEO:
				commandsList.append(['video',StoryTextV2.CGID])
			else:
				newCmd=['portraits',EMPTY_PORTRAIT,EMPTY_PORTRAIT]
				lastBGcmd = getLastCommandOf(commandsList,'bg')
				newCGcmd = StoryTextV2.CGID
				if newCGcmd in backgroundRemapData:
					newCGcmd = backgroundRemapData[newCGcmd]

				if not lastBGcmd or (lastBGcmd and lastBGcmd[1]!= newCGcmd): #Skip duplicates
					commandsList.append(['bg',newCGcmd])
		else:
			lastBGcmd = getLastCommandOf(commandsList,'bg')
			newBGcmd = StoryTextV2.BGID
			if newBGcmd in backgroundRemapData:
				newBGcmd = backgroundRemapData[newBGcmd]
			#print(lastBGcmd)
			#if lastBGcmd:
			#	print(lastBGcmd[1]==StoryTextV2.BGID)
			if lastBGcmd and lastBGcmd[1] != newBGcmd: #Skip duplicates
				#if StoryTextV2.BGID=="0":
				#	StoryTextV2.BGID="black"
				print("Pushed new BG "+newBGcmd)
				commandsList.append(['bg',newBGcmd])
			elif lastBGcmd==None and newBGcmd!="black":
				print("No previous BG, adding "+newBGcmd)
				commandsList.append(['bg',newBGcmd])
				
			#else:
			#	commandsList.append(['bg','black'])
		
		#This is the zoomed in Seele. EffectID 9 is used here, I think it removes the other portrait.
		#Unfortunately I'm not good with programming. There's also a bug where the wrong portrait is dimmed?
		if StoryTextV2.RoleID==30556:
			newCmd[2]=EMPTY_PORTRAIT
			#[charID,charSpr,shouldDim,shouldMask,x,y,zoom level]
			newCmd[1]=[newCmd[1][0],newCmd[1][1],False,False,0,0,2.0]
		
		#print(newCmd)
		if lastCmd!=newCmd:
			#print(lastCmd,end='')
			#print("!=",end='')
			#print(newCmd)
			commandsList.append(newCmd)
		else:
			#print(lastCmd,end='')
			#print("==",end='')
			#print(newCmd)
			#commandsList.append(newCmd)
			pass
		
		
		#It's named "soundEffect1" due to the site being based off GFL code, just ignore it..
		if StoryTextV2.SoundID != 0:
			if StoryTextV2.SoundID < len(sfxDB):
				commandsList.append(['soundEffect1',sfxDB[StoryTextV2.SoundID]])
			else:
				printError("Sound effect "+str(StoryTextV2.SoundID)+ " is larger than DB! You have an old DB!")

		if StoryTextV2.text > 0 and StoryTextV2.text in textMap:
			allUsedLinesSoFar.append(StoryTextV2.text)
			commandsList.append(['msg']+[StoryTextV2.text]+textMap[StoryTextV2.text]) # type: ignore
		elif StoryTextV2.EffectID[0]==EffectID.VIDEO:
			pass
		else:
			#printWarn("ID "+str(StoryTextV2.text)+" not present in text db, assuming command with no message")
			if StoryTextV2.text <= 0:
				commandsList.append(['msg',StoryTextV2.text]+[""]*5) # type: ignore
			else:
				printWarn("TextMap ID "+str(StoryTextV2.text)+" is missing. Old DB?")
				commandsList.append(['msg',StoryTextV2.text]+["??? (ID missing from TextMap, site is out of date!)"]*5) # type: ignore
		if StoryTextV2.ChoiceID != 0 and choiceDatas!= None:
			#print(StoryTextV2.ChoiceID)
			if StoryTextV2.ChoiceID not in choiceDatas:
				printError(f"ID {StoryTextV2.ChoiceID} is missing from ChoiceDatas. Outdated?")
			else:
				c = choiceDatas[StoryTextV2.ChoiceID]
				commandsList.append(['choice']+c.ChoiceText)
				if len(c.ChoiceStory)>=2 and c.ChoiceStory[0] != 0 and c.ChoiceStory[1] != 0:
					commandsList.append(['nop','CHOICE_DESTS']+c.ChoiceStory)
				elif c.MergedStory!=0:
					commandsList.append(['nop','BRIDGED_PART',c.MergedStory])
				del c
			#print(StoryTextV2)
	if choiceDatas:
		#If this part number is a choice destination, check if there is a part it's supposed to jump to afterwards
		for choice in choiceDatas.values():
			for choiceID in choice.ChoiceStory:
				if choiceID == partNumber:
					if choice.MergedStory != 0:
						#Because multiple BRIDGED_PARTs would break it...
						commandsList.append(['nop',"RETURN_TO_MAIN_BRANCH",choice.MergedStory])
					break
	return commandsList


# u = new UInt8Array("FFFE530075007200700072006900730065000B67CB53EC4E01FF".match(/[0-9a-z]{2}/gi).map(t => parseInt(t, 16));)
# const decoder = new TextDecoder('utf-16');
def encryptPart(cmnds:list, key=0x5C) -> list:
	for cmnd in cmnds:
		if cmnd[0] =="msg":
			for i in range(2,len(cmnd)):
				input_str:str = cmnd[i]
				if input_str:
					#bytes_enc = [int(b) for b in input_str.encode('utf-16')]
					bytes_enc = [int(b) ^ key for b in input_str.encode('utf-16')]
					output_str = bytes(bytes_enc).hex()
					cmnd[i] = "$AMW "+output_str.upper()
				#byes = bytes ^ key
	return cmnds

#This is completely pointless because the filename can be
#used as a permanent hash...
# def getHashFromParts(parts:dict)->str:
# 	keys = list(parts.keys())

# 	begin:int = -1
# 	end:int = -1

# 	firstPart = parts[keys[0]]
# 	lastPart = parts[keys[-1]]
# 	for cmnd in firstPart:
# 		if cmnd[0]=="msg" and cmnd[1] > 0:
# 			begin=cmnd[1]
# 			break
# 	for i in range(len(lastPart)-1,0,-1):
# 		cmnd = lastPart[i]
# 		if cmnd[0]=="msg" and cmnd[1] > 0:
# 			end=cmnd[1]
# 			break
# 	int_hash = int(str(begin)+str(end))
# 	return hex(int_hash)[2:]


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

def findPart(s:StoryDatabase, section:str, part_name:str) -> int:
	chapters:List[Chapter] = s[section]
	for i in range(len(chapters)):
		if chapters[i]['name'] == part_name:
			return i
	return -1


def writeAndReturnPart(parts:dict,name:str,fileName:str,partNames:Union[list,None]=None)->Episode:
	"""Writes the parts to disk, then returns a dict with the information for the database.
	"""
	with open("../avgtxt/"+fileName,'wb') as f:
		f.write(JSON.dumps(parts, sort_keys=False, indent='\t', separators=(',', ': '), ensure_ascii=False).encode('utf8'))
		printOK("Generated "+fileName)

	d:Episode = {
		"name":name,
		"parts":fileName
	}
	if partNames:
		d["part_names"]=partNames # type: ignore
	return d

def writeAndReturnPart2(begin:int,end:int,name:str,customFileName:str="")->Episode:
	"""Same as 1 except uses StoryV2Data"""
	fName="StoryV2Data-"+str(begin)+"-"+str(end+1)+".json"
	if customFileName:
		fName=customFileName
	return writeAndReturnPart(
		{j:convertPart(unconvertedLines_SDataV2,j,colMap_SDataV2,StoryDataType.V2) for j in range(begin,end+1)},
		name,
		fName,
		[j for j in range(begin,end+1)]
	)

def writeAndReturnPart3(begin:int,end:int,name:str,customFileName:str="")->Episode:
	"""Same as 1 except uses ExtData"""
	fName="ExtData-"+str(begin)+"-"+str(end+1)+".json"
	if customFileName:
		fName=customFileName
	return writeAndReturnPart(
		{j:convertPart(unconvertedLines_Ext,j,colMap_Ext) for j in range(begin,end+1)},
		name,
		fName,
		[j for j in range(begin,end+1)]
	)

story:StoryDatabase = {
	"main":[
		{
			"name":"Prologue",
			"episodes":[
				{
					"name":"Prologue",
					"parts":"prologue.json"
				}
			]
		},
		
	],
	"side":[],
	"event":[],
	"crossover":[]
}


#Prologue... Not in the playback archive for some reason.
#Additionally, 1152 runs before 1135 as seen on YouTube but this might be a glitch.
parts_tmp = {
	"1":convertPart(unconvertedLines_Ext,1152,colMap_Ext),
	"2":convertPart(unconvertedLines_Ext,1135,colMap_Ext),
}
with open("../avgtxt/prologue.json",'wb') as f:
	f.write(JSON.dumps(parts_tmp, sort_keys=False, indent='\t', separators=(',', ': '), ensure_ascii=False).encode('utf8'))



#LevelMetaV2 is not understood, but it contains information about levels...
#To get descriptions we'll just reverse search the title
class LevelMetaV2Struct():
	def __init__(self,info) -> None:
		d=info.split("\t")
		if "TEXT" in d[8]:
			tmp=int(d[8][4:])
			if tmp in textMap:
				self.ChapterTitle=[tmp]+textMap[tmp]
			else:
				self.ChapterTitle=[str(tmp)]
		else:
			self.ChapterTitle=[0,d[8]]
		if "TEXT" in d[9]:
			tmp=int(d[9][4:])
			self.ChapterDescription=[tmp]+textMap[tmp]
		else:
			self.ChapterDescription=[0,d[9]]

		tmp=d[11]
		if "TEXT" in tmp:
			tmp=int(tmp[4:])
			if tmp in textMap:
				self.StageName:str=textMap[tmp][0]
			else:
				self.StageName:str=""
		else:
			self.StageName:str=tmp
		pass
LevelMetaV2s:List[LevelMetaV2Struct]=[]
with open("GameData/LevelMetaV2.tsv",'r') as f:
	f.readline()
	while True:
		l=f.readline()
		if not l:
			break
		#I don't think there's any repeated IDs, but regardless we don't care about IDs right now
		LevelMetaV2s.append(LevelMetaV2Struct(l))
#print(LevelMetaV2s[0])

def getLevelMetaFromChapterTitleID(chID:int):
	#print("Searching for "+str(chID))
	for lm in LevelMetaV2s:
		if chID==lm.ChapterTitle[0]:
			#print("Return "+str(lm.ChapterDescription[0]))
			return lm
	#raise KeyError("Chapter ID "+str(chID)+" not present in LevelMetaV2.")
	return None


#All stories in the playback archive.
unconvertedLines_Playback,colMap_playback = getStoryTSV('PlayBackStoryData.tsv')

# Search for matching chapter name
def getIndexFromKey(k:str):
	for i in range(len(story['main'])):
		if story['main'][i]['episodes'][0]['parts'].startswith("type-"+k):
			return i
	return -1


class Source(Enum):
	StoryData=999
	ExtData=2

#ID	Type	ExType	ExTitle	ExTitleText	SeasonID	SeasonTitle	SeasonText	BannerID	BannerTitle	BannerText	Title	TitleText	DialogueID	IsSub	UnlockLevel
class PlayBackStoryTitleData():
	def __init__(self,info) -> None:
		d = info.split("\t")
		self.StoryType = int(d[1])
		'''
		Story types:
		1 = Main?
		2 = Side stories? Halloween event is here?
		'''

		self.ExType = int(d[2]) #Seems to control grouping. Genkai Room and Mysterious Deep are supposed to be in the same group and are both Group 6.
		tmp = int(d[3]) #The chapter title, but I'm not sure how it's determined when there are two different titles in the same group.
		self.StoryTitle:list =[tmp]+textMap[tmp]
		#Column 4 seems to be unused
		self.EpisodeNumber = int(d[5])
		self.EpisodePrefix = int(d[6]) #Episode 1, Episode 2, etc. Or Chapter 1, Chapter 2, etc
		#Column 7 is unused
		#Column 8 is irrelevant (Just the graphic to display in-game)
		self.EpisodeTitle = int(d[9])
		#Column 10 is image, it's unused
		self.ChapterImage=d[10]
		
		self.PartName = int(d[11]) #Segment 1, Segment 2, etc. Sometimes there's names though
		#Column 12 is unused
		
		self.DialogueID = int(d[13])
		'''part to pull from in PlaybackStoryData'''

		self.IsSub:bool = d[14]=="1"
		'''If true, this chapter is an extra chapter'''

		self.unlockLevel:int=int(d[15])
		#2 = Cutscene is loaded from ExtData, 999 = Cutscene is loaded from StoryData
		self.source:Source=Source(int(d[16]))
	
	def getChapterName(self)->str:
		"""Returns the English name of a chapter."""
		if textMap[self.EpisodePrefix][1]==textMap[self.EpisodeTitle][1]: #Have to check by text because the IDs aren't the same sometimes
			#print("Prefix matches name")
			for i in [TEXTMAP_COLUMNS.ENGLISH_RE,TEXTMAP_COLUMNS.ENGLISH]:
				if textMap[self.EpisodePrefix][i]:
					return textMap[self.EpisodePrefix][i]
			return textMap[self.EpisodePrefix][1]
		
		#print("prefix not match name")
		pfx = None
		title = None
		for i in [TEXTMAP_COLUMNS.ENGLISH_RE,TEXTMAP_COLUMNS.ENGLISH]:
			if textMap[self.EpisodePrefix][i]:
				pfx=textMap[self.EpisodePrefix][i]
				break
		for i in [TEXTMAP_COLUMNS.ENGLISH_RE,TEXTMAP_COLUMNS.ENGLISH]:
			if textMap[self.EpisodeTitle][i]:
				title=textMap[self.EpisodeTitle][i]
				break
		if pfx and title:
			return pfx+": "+title
		#print("No translation found, returning CN")
		return textMap[self.EpisodePrefix][1]+": "+textMap[self.EpisodeTitle][1]

	def getChaptername_multilang(self)->List[str]:
		a = [""]*6
		a[0]=str(self.EpisodePrefix)+","+str(self.EpisodeTitle)
		for i in range(len(textMap[self.EpisodePrefix])):
			prefix:Union[str, None] = textMap[self.EpisodePrefix][i]
			title:Union[str, None] = textMap[self.EpisodeTitle][i]

			if not prefix:
				if i==TEXTMAP_COLUMNS.ENGLISH_RE:
					prefix=textMap[self.EpisodePrefix][TEXTMAP_COLUMNS.ENGLISH]
#				else:
#					printError(str(textMap[self.EpisodePrefix]))
#					printError("EpisodePrefix is missing for language "+TEXTMAP_COLUMNS.str(i))
			if not title:
				if i==TEXTMAP_COLUMNS.ENGLISH_RE:
					title=textMap[self.EpisodeTitle][TEXTMAP_COLUMNS.ENGLISH]
#				else:
#					printError("EpisodeTitle is missing for language "+TEXTMAP_COLUMNS.str(i))

			elif str(prefix)==str(title):
				a[i+1]=str(title)
			else:
				a[i+1]=str(prefix)+": "+str(title)
		return a
		#return textMap[self.EpisodeTitle]

	def getStoryTitle(self)->str:
		for i in [TEXTMAP_COLUMNS.ENGLISH_RE,TEXTMAP_COLUMNS.ENGLISH,TEXTMAP_COLUMNS.JAPANESE]: #EN_RE, EN, JP
			if self.StoryTitle[i+1]:
				return self.StoryTitle[i+1]
		#CN
		return self.StoryTitle[TEXTMAP_COLUMNS.CHINESE+1]

playbackData:List[PlayBackStoryTitleData] = []
with open(os.path.join("GameData",'PlayBackStoryTitleData.tsv'),'r') as storyDatabase:
	storyDatabase.readline()
	storyDatabase.readline()
	storyDatabase.readline()
	storyDatabase.readline()
	while True:
		l = storyDatabase.readline()
		if not l.strip():
			break
		playbackData.append(PlayBackStoryTitleData(l))

def writePlaybackData():
	parts = {}

	for i in range(len(playbackData)):
		#lastData = playbackData[i]
		thisData:PlayBackStoryTitleData = playbackData[i]
		
		if thisData.source==Source.StoryData:
			newPart = convertPart(unconvertedLines_Playback,thisData.DialogueID,colMap_playback, StoryDataType.PlaybackStoryData)
		else:
			newPart = convertPart(unconvertedLines_Ext,thisData.DialogueID,colMap_Ext)
		if newPart:

			#Add to parts dict, contains the data for this part.
			parts[thisData.DialogueID]=newPart
			if thisData.DialogueID==91:
				parts[thisData.DialogueID].insert(0,['bgm','Nier/The Sound of the End'])
				parts[thisData.DialogueID].append(['video',"FirstRoundED"])
				for p in range(len(parts[thisData.DialogueID])):
					cmnd = parts[thisData.DialogueID][p]
					if cmnd[0]=='msg' and cmnd[1]==251468:
						parts[thisData.DialogueID].insert(p,['bgm',"Nier/Faltering Prayer - Starry Sky"])
						break
			elif thisData.DialogueID==54 or thisData.DialogueID==57:
				parts[thisData.DialogueID].insert(0,['bgm','Nier/Amusement Park'])
			elif thisData.DialogueID==89:
				parts[thisData.DialogueID].insert(0,['bgm','Nier/The Sound of the End Quiet'])


		if i==len(playbackData)-1 or thisData.EpisodeNumber != playbackData[i+1].EpisodeNumber:
			#if i < len(playbackData)-1:
			#	print(thisData.getStoryTitle()+" "+str(thisData.EpisodeNumber)+" != "+thisData.getStoryTitle()+" "+str(playbackData[i+1].EpisodeNumber))
			if parts:
				fileName = "type-"+str(thisData.StoryType)+"-"+str(thisData.ExType)+"-chapter-"+str(thisData.EpisodeNumber)+'-'+str(thisData.DialogueID)+'.json'
				print(parts.keys())
				with open("../avgtxt/"+fileName,'wb') as f:
					f.write(JSON.dumps(parts, sort_keys=False, indent='\t', separators=(',', ': '), ensure_ascii=False).encode('utf8'))
					print("Generated "+fileName+" containing "+str(len(parts)))

				idx = getIndexFromKey(str(thisData.StoryType)+"-"+str(thisData.ExType))
				if idx==-1:
					story['main'].append({
						"name":thisData.getStoryTitle(),
						"name_multilang":thisData.StoryTitle,
						#"name_short":"HG2 x GFL",
						"episodes":[]
					})
					idx=len(story['main'])-1
				story['main'][idx]['episodes'].append({
					"name":thisData.getChapterName(),
					"name_multilang":thisData.getChaptername_multilang(),
					"parts":fileName
				})
				print(story['main'][idx]['episodes'][-1])
				lm = getLevelMetaFromChapterTitleID(thisData.EpisodeTitle)
				if lm:
					#TODO: Description doesn't support multilanguage yet
					if lm.ChapterDescription[TEXTMAP_COLUMNS.ENGLISH_RE+1]:
						story['main'][idx]['episodes'][-1]['description']=lm.ChapterDescription[TEXTMAP_COLUMNS.ENGLISH_RE+1]
					else:
						story['main'][idx]['episodes'][-1]['description']=lm.ChapterDescription[TEXTMAP_COLUMNS.ENGLISH+1]
					story['main'][idx]['episodes'][-1]['description_multilang'] = lm.ChapterDescription
				elif thisData.DialogueID == 284:
					story['main'][idx]['episodes'][-1]['description']="It is highly recommended for you to read Sin's manga chapters first for context in part 6: https://mangadex.org/chapter/b75c6a9f-324e-4356-99db-8c19ae54c2fa/1"
			parts={}

if EXPORT_LIBRARY:
	writePlaybackData()
	retro_idx = findPart(story,'main','Retrospective Chapter')
	story['main'][retro_idx]['color'] = "dodgerblue"

	reborn_idx = findPart(story,'main',"Reborn Chapter")
	story['main'][reborn_idx]['episodes'].append(writeAndReturnPart3(3935,4008,"Chapter 13: Houkai World"))
	story['main'][reborn_idx]['episodes'].append(writeAndReturnPart3(4309,4383,"Chapter 14: Future Like the Wind"))
	story['main'][reborn_idx]['episodes'].append(writeAndReturnPart2(10071,10124,"Chapter 15: Eye of the Universe (Part 1)","StoryV2Data-ch15-0.json"))
	story['main'][reborn_idx]['episodes'].append(writeAndReturnPart2(10125,10155,"Chapter 15.1: Eye of the Universe (Part 2)","StoryV2Data-ch15-1.json"))
	story['main'][reborn_idx]['episodes'].append(writeAndReturnPart2(10156,10158,"Chapter 15.4: Eye of the Universe (Interlude)","StoryV2Data-ch15-4.json"))
	story['main'][reborn_idx]['episodes'].append(writeAndReturnPart2(10159,10272,"Chapter 15.5: Eye of the Universe (Part 3)","StoryV2Data-ch15-5.json"))
	story['main'][reborn_idx]['episodes'].append(writeAndReturnPart2(10273,10298,"Chapter 15.6: Eye of the Universe (Part 4)","StoryV2Data-ch15-6.json"))
	story['main'][reborn_idx]['episodes'].append(writeAndReturnPart2(10299,10301,"Chapter 15.9: Eye of the Universe (Ending)","StoryV2Data-ch15-9.json"))
	story['main'][reborn_idx]['episodes'].append(writeAndReturnPart2(10302,10309,"Chapter 15.95: Eye of the Universe (Epilogue)","StoryV2Data-ch15-95.json"))
	story['main'][reborn_idx]['color'] = "blueviolet"

	legacy_idx = findPart(story,"main","Chapter of Smriti")
	story['main'][legacy_idx]['color'] = "maroon"
	#reborn:Chapter = story['main'][reborn_idx]
	#reborn['episodes']

#sys.exit(1)

#Now we do the Fire Moth DLC!
class KyusyoMissionDataStruct():
	def __init__(self,info) -> None:
		d = info.split("\t")
		self.MissionID = int(d[0])
		self.ParentID = [int(a) for a in d[1][:-1].split(';')]
		#d[2] is useless
		#self.ParentStoryID = int(d[3])
		#MarkForMemoryID = d[4]

		self.ShowType = int(d[5])
		'''ShowType: Main line = 1, branch line = 2'''
		
		# 1 general; 2 limited time; 3 daily; 4 weekly reset;
		#self.DependType = int(d[6])
		#LevelRequiredMin = d[7]
		#LevelRequiredMax is never used (d[8])
		self.Missionname_multilang=[d[9]]+textMap[int(d[9])]
		self.MissionName:str = self.Missionname_multilang[1]
		if d[10] != "0":
			txtArr = textMap[int(d[10])]
			#if textArr[5]:
			self.MissionDesc = txtArr[TEXTMAP_COLUMNS.ENGLISH_RE] if txtArr[TEXTMAP_COLUMNS.ENGLISH_RE] else txtArr[TEXTMAP_COLUMNS.ENGLISH]
		else:
			self.MissionDesc=""
		self.MissionDescTextID:int = int(d[10])

		#If ParentID is 999 this isn't a range, but it seems like
		#the next ID is used in a different part
		#If StoryIDEnd is 0, I have no idea what happens.
		#Since the end tag makes no sense, I'm just going to guess by finding the next closest start.
		self.StoryIDStart = int(d[11])
		self.StoryIDEnd = int(d[12])

		self.StoryIDMemory = int(d[13])
		'''"Story id triggered after being set as a recall item"... Whatever that means.'''

		self.ChapterNum = int(d[16])

kyusyoMissionDatas:List[KyusyoMissionDataStruct] = []
with open("GameData/KyusyoMissionData.tsv",'r') as f:
	f.readline()
	f.readline()
	f.readline()
	f.readline()
	while True:
		l = f.readline()
		if not l.strip():
			break
		kyusyoMissionDatas.append(KyusyoMissionDataStruct(l))

KyusyoChoicePartsList:Dict[int,StoryChoiceData] = {}
with open("GameData/KyusyoStoryChoiceData.tsv",'r') as f:
	f.readline()
	f.readline()
	f.readline()
	f.readline()
	while True:
		l = f.readline()
		if not l.strip():
			break
		t=l.split("\t")
		KyusyoChoicePartsList[int(t[0])]=StoryChoiceData(t)

KyusyoStoryPartsList = []
for mission in kyusyoMissionDatas:
	KyusyoStoryPartsList.append(mission.StoryIDStart)
KyusyoStoryPartsList.sort()

#print([mission.StoryIDStart for mission in kyusyoMissionDatas])
#print(KyusyoStoryPartsList)
#sys.exit(0)

def getNextClosestEndPart(start:int)->int:
	if start==0:
		return 17 #Because it will skip the first index... Yeah it's dumb
	for n in KyusyoStoryPartsList:
		if start > n or start==n:
			#print(str(start)+" < "+str(n))
			continue
		else:
			#print("Closest to "+str(start)+" is "+str(n))
			return n
	#print("No end, returning final part")
	return 1429

def writeFireMothData():
	#ConvertedKyusyoData = []
	for i in range(8):
		story['side'].append({
			"name":"Chapter "+str(i), #Yes it starts on chapter 0 lol
			"episodes":[]
		})
	story['side'].append({
		"name":"Unused data?",
		"episodes":[]
	})
	


	for i in range(len(kyusyoMissionDatas)):
		thisMission:KyusyoMissionDataStruct = kyusyoMissionDatas[i]

		parts:Dict[int,List[Any]] = {}
		#print("START: "+str(thisMission.StoryIDStart)+" | END: "+str(getNextClosestEndPart(thisMission.StoryIDStart)))
		#Mission has no story?
		if thisMission.StoryIDStart==0:
			continue
		elif thisMission.MissionID==2: #First mission
			thisMission.StoryIDStart=0
		for j in range(thisMission.StoryIDStart,getNextClosestEndPart(thisMission.StoryIDStart)):
			if j in unconvertedLines_Kyusyo:
				parts[j] = convertPart(unconvertedLines_Kyusyo,j,colMap_Kyusyo,StoryDataType.V1,KyusyoChoicePartsList)
				if j==1:
					hasSoundEffect:bool = False
					for line in parts[j]:
						if line[0]=="soundEffect1":
							hasSoundEffect=True
							break
					if hasSoundEffect==False:
						printError("KyusyoData missing sound effects.")
						sys.exit(-1)
				if j==223:
					parts[j].insert(0,['bgm',"Nier/Significance"]) #Faltering Prayer - Dawn Breeze might also work?
				elif j==226:
					parts[j].insert(0,['bgm','Nier/Blissful Death'])
				elif j==227:
					parts[j].insert(0,['bgm',"Nier/Faltering Prayer - Starry Sky"])
				elif j==228:
					parts[j].insert(0,['bgm',"Nier/Faltering Prayer - No Vocals"])
				elif j==242:
					parts[j].insert(0,['bgm',"Nier/Weight of the World - No Vocals"])
				elif j==157:
					for p in range(len(parts[j])):
						cmnd = parts[j][p]
						if cmnd[0]=='msg' and cmnd[1]==301586:
							parts[j].insert(p,['bgm',"Nier/The Dark Colossus Destroys All"])
							break

			#else:
			#	print("No DialogueID "+str(j))
		print(parts.keys())
		if parts:
			fName = "StoryKyusyoData-chapter-"+str(thisMission.ChapterNum)+"-"+str(thisMission.MissionID)+'.json'
			
			toAdd = thisMission.ChapterNum
			if thisMission.StoryIDEnd > 900 and thisMission.StoryIDEnd < 1000:
				#Not sure how this works, but these parts exist
				parts[thisMission.StoryIDEnd] = convertPart(unconvertedLines_Kyusyo,thisMission.StoryIDEnd,colMap_Kyusyo,StoryDataType.V1)
				toAdd=8
			elif thisMission.MissionID == 122:
				parts[1429] = convertPart(unconvertedLines_Kyusyo,1429,colMap_Kyusyo)

			part_names:List[Any] = list(parts.keys())
			#print(part_names)
			for pn in range(len(part_names)):
				for c in KyusyoChoicePartsList.values():
					#print(c.Choice1Story)
					for ii in range(len(c.ChoiceStory)):
						if c.ChoiceStory[ii]==part_names[pn]:
							#print(str(part_names[pn])+" == "+str(c.Choice1Story))
							part_names[pn]="If choice "+str(ii+1)+" was picked:"

			mName = thisMission.MissionName
			if thisMission.ShowType==2:
				mName="(Sub) "+mName
			story['side'][toAdd]['episodes'].append({
				"name":mName,
				"name_multilang":thisMission.Missionname_multilang,
				"parts":fName,
				"part_names":part_names
			})
			if thisMission.MissionDesc != "":
				story['side'][thisMission.ChapterNum]['episodes'][-1]["description"]=thisMission.MissionDesc
				story['side'][thisMission.ChapterNum]['episodes'][-1]["description_multilang"] = [thisMission.MissionDescTextID] + textMap[thisMission.MissionDescTextID]
				if thisMission.ShowType==2:
					for m in kyusyoMissionDatas:
						if m.MissionID==thisMission.ParentID[0]:
							story['side'][thisMission.ChapterNum]['episodes'][-1]["description"]+="<br>Unlocked after mission \""+m.MissionName+"\"" #type: ignore
							break
			with open("../avgtxt/"+fName,'wb') as f:
				f.write(JSON.dumps(parts, sort_keys=False, indent='\t', separators=(',', ': '), ensure_ascii=False).encode('utf8'))
				printOK("Generated "+fName)
		else:
			printWarn("Mission with ID "+str(thisMission.MissionID)+" had no parts?")

	# finalpart = {
	# 	1429:convertPart(unconvertedLines_Kyusyo,1429,colMap_Kyusyo)
	# }
	
	# story['side'].append({
	# 	"name":"100% Completion bonus",
	# 	"episodes":[
	# 		writeAndReturnPart(finalpart,"Final Part","StoryKyusyoData-chapter-7-1429.json")
	# 	]
	# })
	story['side'][-1]['episodes'][0]["description"]="Congratulations, you are the ultimate player!"
	#I think we have every single part, so this isn't necessary
	"""unknownKyusyoData = []
	for i in range(0,14):
		parts = {}
		for j in range(i*10,i*10+10):
			if j in unconvertedLines_Kyusyo:
				parts[j]=convertPart(unconvertedLines_Kyusyo,j)
			else:
				print("No DialogueID "+str(j))
		print(parts.keys())
		
		if parts: #Do not add empty data
			unknownKyusyoData.append(writeAndReturnPart(
				parts,
				"Parts "+str(i*10)+"-"+str(i*10+9),
				"StoryKyusyoData-unk-"+str(i)+'.json',
				list(parts.keys())
			))
			
	story['side'].append({
		"name":"Unknown Kyusyo Data",
		"episodes":unknownKyusyoData
	})"""

	#SIKE I forgot one

if EXPORT_FIRE_MOTH:
	writeFireMothData()
#sys.exit(0)


#Era ZERO... Which was cancelled, by the way. There's nothing after the first two chapters.
class DLC2MissionData():
	def __init__(self,info) -> None:
		d = info.split("\t")
		self.MissionName=textMap[int(d[0])][0]
		self.MissionDesc=textMap[int(d[1])][0]
		self.StoryIDEnd=int(d[2])

def writeDLC2Data():
	#The real database is stupid so here's a modified one with the correct information.
	#The third column is the end, and it goes until the end of the previous column.
	#I might have gotten it wrong since there's no guarentee these missions even have cutscenes but whatever I don't care
	"""
	NameText	DespText	StoryIDStart	StoryIDEnd
	描述	描述	开启时剧情	交付时剧情
	Client	Client	Client	Client
	int	int	int	int
	"""

	dlc2Information_tsv = ["""356002	356101	4
356003	356102	6
356004	356103	9
356005	356104	10
356006	356105	11
356007	356106	13
356008	356107	14
356009	356108	15
356010	356109	16""","""356011	356110	17
356012	356111	18
356013	356112	19
356014	356113	22
356015	356114	23
356016	356115	24
356017	356116	27
356018	356117	28
356019	356118	29
356020	356119	30
356021	356120	33
356022	356121	34
356023	356122	35"""]

	#There's only one choice, since it was cancelled.
	DLC2Choices:Dict[int,StoryChoiceData] = {}
	with open("GameData/DLCStoryChoiceData.tsv",'r') as f:
		f.readline()
		f.readline()
		f.readline()
		f.readline()
		while True:
			l = f.readline()
			if not l.strip():
				break
			t=l.split("\t")
			DLC2Choices[int(t[0])]=StoryChoiceData(t)

	for i in range(len(dlc2Information_tsv)):

		dlc2Information=[DLC2MissionData(info) for info in dlc2Information_tsv[i].splitlines()]
		dlc2Datas=[]
		for j in range(0,len(dlc2Information)):
			thisInfo:DLC2MissionData=dlc2Information[j]
			startAt=0
			if i==1:
				startAt=16
			if j>0:
				startAt=dlc2Information[j-1].StoryIDEnd+1

			
			
			if j==0:
				#MIHOYO IS IS SO HARD TO PUT YOUR PARTS IN A NORMAL ORDER INSTEAD OF PUTTING 998 AND 999 BEFORE 1
				parts = {
					"-1":convertPart(unconvertedLines_DLC2,998,colMap_DLC2,StoryDataType.V1,DLC2Choices),
					"0":convertPart(unconvertedLines_DLC2,999,colMap_DLC2,StoryDataType.V1,DLC2Choices),
					"1":convertPart(unconvertedLines_DLC2,1,colMap_DLC2,StoryDataType.V1,DLC2Choices),
					"2":convertPart(unconvertedLines_DLC2,2,colMap_DLC2,StoryDataType.V1,DLC2Choices),
					"3":convertPart(unconvertedLines_DLC2,3,colMap_DLC2,StoryDataType.V1,DLC2Choices),
					"4":convertPart(unconvertedLines_DLC2,4,colMap_DLC2,StoryDataType.V1,DLC2Choices),
				}
			else:
				parts={k:convertPart(unconvertedLines_DLC2,k,colMap_DLC2,StoryDataType.V1,DLC2Choices) for k in range(startAt,thisInfo.StoryIDEnd+1)}

			dlc2Datas.append(writeAndReturnPart(
				parts,
				thisInfo.MissionName,
				"DLC2-"+str(startAt)+"-"+str(thisInfo.StoryIDEnd)+".json",
				#list(parts.keys())
			))
			dlc2Datas[-1]['description']=thisInfo.MissionDesc
			

		story['event'].append({
			"name":"Era ZERO Chapter "+str(i+1),
			"episodes":dlc2Datas
		})
if EXPORT_DLC2:
	writeDLC2Data()
#sys.exit(0)

#ABANDON ALL HOPE, YE WHO ENTER HERE
#"Who needs file structures anyways" - The complete lunatics at mihoyo that think this is even remotely okay
from kizunaToJSON import PartnerPosterData, PartnerStoryHeadData



class PartnerStoryStruct():
	def __init__(self,tsv:List[str]) -> None:
		self.text=int(tsv[2][4:])
		if tsv[1][0]=="2": #WTF WHY WOULD YOU DO THIS
			tsv[1]='1'+tsv[1][1:]
			self.PortraitPosition:Literal[1,2]=2 #This isn't really needed since there's usually always just two
		else:
			self.PortraitPosition:Literal[1,2]=1
		self.FigureID=int(tsv[1])
		#if self.FigureID
		self.RoleFace=int(tsv[3])

#import BuildLibrary
#libraryDatas:List[BuildLibrary.LibraryData]=BuildLibrary.getLibraryDatas(textMap)

def convertPartnerStory(linesToConvert:List[Any])->List[List[Any]]:
	commandsList:List[List[Any]]=[]

	structs:List[PartnerStoryStruct]=[]
	for unConvStoryText in linesToConvert:
		structs.append(PartnerStoryStruct(unConvStoryText))
	if len(structs)<2:
		print("There are not enough structs!!")
		return commandsList
	
	#commandsList.append([ #It's not really accurate, I think it uses RoleSide in the figure db
	#	'portraits',
	#	[structs[0].FigureID,structs[0].RoleFace,False],
	#	[structs[1].FigureID,structs[1].RoleFace,True]
	#])
	for i in range(len(structs)):
		partnerStoryLine = structs[i]

		lastCmd = getLastCommandOf(commandsList,'portraits')
		if not lastCmd:
			#print("No last cmd")
			newCmd=['portraits',EMPTY_PORTRAIT,EMPTY_PORTRAIT]
		else:
			#print(lastCmd)
			newCmd = ['portraits',lastCmd[1].copy(),lastCmd[2].copy()]
			
		#If opposite side exists, dim it
		if newCmd[getOpp(partnerStoryLine.PortraitPosition)][0]!='':
			newCmd[getOpp(partnerStoryLine.PortraitPosition)][2]=True
		#

		if partnerStoryLine.FigureID < 0:
			#print("Ignoring unknown RoleID: "+str(RoleID))
			pass
		else:
			if partnerStoryLine.FigureID in storyFigueSettingData:
				pInfo = storyFigueSettingData[partnerStoryLine.FigureID]
				#RoleFace 1 is identical to 0, but the story portrait database generator handles this anyways
				newCmd[partnerStoryLine.PortraitPosition]=[partnerStoryLine.FigureID,partnerStoryLine.RoleFace,False]
				lastSpeakerName = getLastCommandOf(commandsList,'speaker')
				if not lastSpeakerName or lastSpeakerName[1] != pInfo.SpeakerName:
					commandsList.append(['speaker', pInfo.SpeakerName ])
			else:
				#print("ID "+str(StoryTextV2.RoleID)+" does not exist in portrait/name DB")
				commandsList.append(['speaker',"Missing ID " +str(partnerStoryLine.FigureID)+" (Removed from DB?)"])
		
		if lastCmd!=newCmd:
			commandsList.append(newCmd)

		if partnerStoryLine.text > 0 and partnerStoryLine.text in textMap:
			commandsList.append(['msg']+[partnerStoryLine.text]+textMap[partnerStoryLine.text]) # type: ignore
		#else:
		#	print("ID "+str(partnerStoryLine.text)+" not present in text db, assuming command with no message")
	return commandsList

def writePartnerStories():
	partnerStoryData,partnerColMap = getStoryTSV("PartnerStoryData.tsv")
	partnerPosterData:Dict[int,PartnerPosterData] = {}
	with open("GameData/PartnerPosterData.tsv",'r') as f:
		f.readline()
		while True:
			line = f.readline()
			if not line:
				break
			info=line.split('\t')
			
			data = PartnerPosterData(info,textMap,storyFigueSettingData)
			partnerPosterData[data.PosterID]=data
	"""
		Structure example:
		"6":[
			cutscene1,
			cutscene2,
			etc
		],
		"7":[
			...
		]
	"""
	partnerStoryHeadData:Dict[int,List[PartnerStoryHeadData]]={}
	with open("GameData/PartnerStoryHeadData.tsv",'r') as f:
		f.readline()
		lastPoster=-1
		while True:
			line = f.readline()
			if not line:
				break
			d = PartnerStoryHeadData(line.split('\t'),textMap)
			
			if d.Poster not in partnerStoryHeadData:
				partnerStoryHeadData[d.Poster]=[]
			partnerStoryHeadData[d.Poster].append(d)

			if lastPoster==-1:
				lastPoster=d.Poster
			elif lastPoster!=d.Poster:
				partnerStoryHeadData[lastPoster].sort(key=lambda x: x.StoryOrder)
			lastPoster=d.Poster
	#print(partnerStoryHeadData[6])
	#for p in partnerStoryHeadData[6]:
	#	print(p)
	partnerEpisodes=[]
	for poster in partnerStoryHeadData:
		partnerStoriesInfo=partnerStoryHeadData[poster]

		#It turns out there are no stories with unknown posters in the first place, so you can just continue

		# if poster in partnerPosterData:
		# 	fileName = "PartnerStory-"+str(partnerPosterData[poster].PortraitID)+".json"
		# 	episodeName = partnerPosterData[poster].Name[0]
		# else:
		# 	print("This story has no poster associated with it!")
		# 	fileName = "PartnerStory-unk-"+str(poster)+".json"
		# 	episodeName = "Unknown Partner ID"+str(poster)
		# 	#continue
		if poster not in partnerPosterData:
			continue
		fileName = "PartnerStory-"+str(partnerPosterData[poster].PortraitID)+".json"
		episodeName = partnerPosterData[poster].Name[0]

		parts = {}
		part_names = []
		for st in partnerStoriesInfo:
			if st.StoryID in partnerStoryData:
				parts[st.StoryID] = convertPartnerStory(partnerStoryData[st.StoryID])
				part_names.append(st.Title[2]) #This is wrong, TitleText is used for short stories, not these long ones...
			else:
				print("There is no partner story with ID "+str(st.StoryID))
		if len(parts) > 0:
			with open("../avgtxt/"+fileName,'wb') as f:
				f.write(JSON.dumps(parts, sort_keys=False, indent='\t', separators=(',', ': '), ensure_ascii=False).encode('utf8'))
				print("Generated "+fileName+" containing "+str(len(parts)))
			
			partnerEpisodes.append({
				'name':episodeName,
				'parts':fileName,
				'part_names':part_names
			})


	story['event'].append({
		"name":"Partner Stories (Removed)",
		"episodes":partnerEpisodes
	})

	def foundStory(storyNum:int)->bool:
		for k in partnerStoryHeadData:
			for pshd in partnerStoryHeadData[k]:
				if pshd.StoryID==p:
					return True
		return False


	#unusedPartnerEpisodes = []
	#parts = {}
	#Actually there aren't any that aren't used...
	for p in partnerStoryData:
		if not foundStory(p):
			print("Partner story "+str(p)+" is not used.")
			# parts[p] = convertPartnerStory(partnerStoryData[p])
			# if len(p)>9:
			# 	with open("../avgtxt/"+fileName,'wb') as f:
			# 		f.write(JSON.dumps(parts, sort_keys=False, indent='\t', separators=(',', ': '), ensure_ascii=False).encode('utf8'))
			# 		print("Generated "+fileName+" containing "+str(len(parts)))

if EXPORT_PARTNERS:
	writePartnerStories()
else:
	story['event'].append({
		"name":"Partner Stories (Removed)",
		"episodes":[
			{
				"name": "Brynhild",
				"parts": "PartnerStory-1006.json",
				"part_names": [
					"身の上",
					"武器",
					"外見の裏側",
					"潔癖症",
					"刑罰",
					"逸話",
					"友人関係"
				]
			},
			{
				"name": "Lucian Treasure",
				"parts": "PartnerStory-1003.json",
				"part_names": [
					"帝国創設の日",
					"賢王の価値",
					"天敵",
					"前代未聞の統一",
					"頂上決戦",
					"第二次領土拡張",
					"帝国の破滅"
				]
			},
			{
				"name": "Judah's Oath",
				"parts": "PartnerStory-1002.json",
				"part_names": [
					"忠誠",
					"重量",
					"帰属",
					"遺憾",
					"変化",
					"懺悔",
					"依頼"
				]
			},
			{
				"name": "M134 Mini Machinegun",
				"parts": "PartnerStory-1004.json",
				"part_names": [
					"指名手配",
					"生物X...修正：兵器",
					"愉快犯",
					"消えた怪物",
					"新たな楽園",
					"宿敵",
					"心の準備を"
				]
			},
			{
				"name": "Liv",
				"parts": "PartnerStory-1005.json",
				"part_names": [
					"トップメイド",
					"忍耐力"
				]
			},
			{
				"name": "Sonic",
				"parts": "PartnerStory-1007.json",
				"part_names": [
					"学園の古い伝説",
					"貧乏な出自",
					"難儀して前に這う者",
					"喧嘩上等",
					"設定の衝突",
					"恋という痛み",
					"新たな学園の伝説"
				]
			},
			{
				"name": "Vader",
				"parts": "PartnerStory-1008.json",
				"part_names": [
					"錬金",
					"薬品",
					"魔女",
					"魂の火",
					"正反対",
					"販売促進",
					"謎の塊"
				]
			},
			{
				"name": "Unusual Killer",
				"parts": "PartnerStory-1009.json",
				"part_names": [
					"暴食",
					"狼霊",
					"駆霊",
					"敗北",
					"契約",
					"雷夜",
					"服従させる"
				]
			},
			{
				"name": "Chronos",
				"parts": "PartnerStory-1010.json",
				"part_names": [
					"時間の神",
					"身をもって体験",
					"普通の人間",
					"能力の封印",
					"ルールの確信",
					"薄れゆく記憶",
					"敬服すべき者"
				]
			},
			{
				"name": "Fenrir",
				"parts": "PartnerStory-10201.json",
				"part_names": [
					"凶暴な野獣",
					"野生の封印",
					"意志の破壊",
					"性格の急変",
					"暴かれた本性",
					"流刑",
					"真実の牙"
				]
			},
			{
				"name": "Host Dolly",
				"parts": "PartnerStory-1021.json",
				"part_names": [
					"実験",
					"自分の部屋",
					"悪霊",
					"失敗",
					"寄生",
					"恐怖",
					"報告"
				]
			},
			{
				"name": "Lazy Dolly",
				"parts": "PartnerStory-1022.json",
				"part_names": [
					"出勤状況",
					"名前",
					"枕",
					"寝たふり",
					"弱点",
					"仕事",
					"データ"
				]
			},
			{
				"name": "Aresattack",
				"parts": "PartnerStory-1023.json",
				"part_names": [
					"引き寄せられし人",
					"破滅された者たち",
					"横槍を受けた戦史",
					"悩み多き神",
					"無視された人間語",
					"認められた弟子",
					"理解を得た戦神"
				]
			},
			{
				"name": "Red Dolly",
				"parts": "PartnerStory-1024.json",
				"part_names": [
					"神社にまつわる噂について",
					"厄にまつわる噂について",
					"工場にまつわる噂について",
					"紅贄にまつわる噂について",
					"爆発の真相について",
					"記憶の真相について",
					"職責の真相について"
				]
			},
			{
				"name": "Hel's curse",
				"parts": "PartnerStory-1025.json",
				"part_names": [
					"力",
					"厄の身",
					"魔法の瓶",
					"世界の終わり",
					"占い",
					"バランス",
					"家族"
				]
			},
			{
				"name": "Mjolnir",
				"parts": "PartnerStory-1027.json",
				"part_names": [
					"正義の暇人",
					"雑務の達人",
					"平和な一日",
					"正義の化身",
					"宿敵降臨",
					"初めての謀略",
					"初心に回帰"
				]
			},
			{
				"name": "Verdandi",
				"parts": "PartnerStory-1029.json",
				"part_names": [
					"ベルスーズ序章",
					"悠々自適の女神",
					"安定しない人",
					"本物の引きこもり",
					"仕事って、何？",
					"無意味な「現在」",
					"今が最高"
				]
			},
			{
				"name": "Alberich",
				"parts": "PartnerStory-10311.json",
				"part_names": [
					"気前よし",
					"花の命は短し",
					"鍛冶屋",
					"種族の弱み",
					"子供の友",
					"冒険精神",
					"簡単な装い",
					"育児サロン"
				]
			},
			{
				"name": "Urd",
				"parts": "PartnerStory-1030.json",
				"part_names": [
					"ウルズ序章",
					"氷の女神",
					"虚弱な女神",
					"「過去」の見方",
					"曖昧になった記憶",
					"記憶を求めて",
					"記憶を改ざんする意味"
				]
			},
			{
				"name": "Skuld",
				"parts": "PartnerStory-1032.json",
				"part_names": [
					"スクルド序章",
					"未来を焼き尽くす女神",
					"女神のお仕事",
					"スクルドの本",
					"未来をあざわらう者",
					"避けられない未来",
					"灼熱の未来"
				]
			},
			{
				"name": "Raiden Seako",
				"parts": "PartnerStory-1037.json",
				"part_names": [
					"身元",
					"新婦",
					"動と静",
					"好きなこと",
					"嫌いなこと",
					"花束",
					"願い"
				]
			},
			{
				"name": "Selina",
				"parts": "PartnerStory-1036.json",
				"part_names": [
					"キアナについて",
					"舞踏会について",
					"好きなことについて",
					"付き合うについて",
					"スキンケアについて",
					"料理について",
					"恋愛について"
				]
			},
			{
				"name": "Athena",
				"parts": "PartnerStory-1035.json",
				"part_names": [
					"詩と彼女",
					"神殿と彼女",
					"信奉者と彼女 Ⅰ",
					"美と彼女",
					"音楽と彼女",
					"神王と彼女",
					"信奉者と彼女 Ⅱ"
				]
			},
			{
				"name": "Hell",
				"parts": "PartnerStory-1046.json",
				"part_names": [
					"臆病",
					"明事",
					"前髪",
					"友だち",
					"魔眼",
					"任務",
					"うわさ"
				]
			},
			{
				"name": "Raphael's Emblem",
				"parts": "PartnerStory-1049.json",
				"part_names": [
					"名前",
					"情報屋",
					"嫌いなこと",
					"紋章のクローゼット",
					"悪趣味",
					"黒幕",
					"もしヘラ"
				]
			},
			{
				"name": "Lieselotte's Emblem",
				"parts": "PartnerStory-1050.json",
				"part_names": [
					"名前",
					"情報屋",
					"嫌いなこと",
					"紋章のクローゼット",
					"悪趣味",
					"黒幕",
					"もしヘラ"
				]
			},
			{
				"name": "Hecate's Emblem",
				"parts": "PartnerStory-1051.json",
				"part_names": [
					"名前",
					"情報屋",
					"嫌いなこと",
					"紋章のクローゼット",
					"悪趣味",
					"黒幕",
					"もしヘラ"
				]
			},
			{
				"name": "Summer Night",
				"parts": "PartnerStory-1052.json",
				"part_names": [
					"浴衣愛好者",
					"かすかな香り",
					"ちびっ子",
					"おちょこちょい",
					"小さな悩み",
					"童謡",
					"相似点"
				]
			},
			{
				"name": "Baskerville",
				"parts": "PartnerStory-1053.json",
				"part_names": [
					"せっかち探偵",
					"バスクビールと猟犬",
					"探偵の仕事仲間",
					"怪しい噂",
					"探偵の嗅覚",
					"せっかちとのんびり屋",
					"怪談"
				]
			},
			{
				"name": "Einheriar",
				"parts": "PartnerStory-1054.json",
				"part_names": [
					"酒飲み",
					"自慢話",
					"戦闘マニア",
					"貧血",
					"不運",
					"ツケ",
					"酔っぱらい"
				]
			},
			{
				"name": "Dragon jade",
				"parts": "PartnerStory-1055.json",
				"part_names": [
					"居場所",
					"カップル",
					"錦鯉",
					"世話",
					"憂鬱",
					"レトロ趣味",
					"龍になる"
				]
			},
			{
				"name": "Toreador ",
				"parts": "PartnerStory-1062.json",
				"part_names": [
					"芸術一家",
					"一族集結",
					"対称の美",
					"お嬢さま",
					"警告",
					"吸血",
					"雨傘"
				]
			},
			{
				"name": "Death Sonata",
				"parts": "PartnerStory-1063.json",
				"part_names": [
					"吟遊詩人",
					"鎌の竪琴",
					"鎮魂の曲",
					"体が勝手に動き出す",
					"ゾンビパーティー",
					"白髪について",
					"死神の命"
				]
			},
			{
				"name": "Mistletoe",
				"parts": "PartnerStory-1064.json",
				"part_names": [
					"伝説",
					"裏切り",
					"現在",
					"長い髪",
					"夢の中",
					"愛情",
					"秘密"
				]
			},
			{
				"name": "Siri·Kira",
				"parts": "PartnerStory-1068.json",
				"part_names": [
					"リーダー",
					"最高の笑顔"
				]
			},
			{
				"name": "Judah·Kira",
				"parts": "PartnerStory-1069.json",
				"part_names": [
					"プレッシャー",
					"悩みのタネ"
				]
			},
			{
				"name": "Mistletoe·Kira",
				"parts": "PartnerStory-1070.json",
				"part_names": [
					"立ち上る湯気",
					"緊張"
				]
			},
			{
				"name": "Selena·Kira",
				"parts": "PartnerStory-1071.json",
				"part_names": [
					"広報",
					"完璧な女神"
				]
			},
			{
				"name": "Requiem·Kira",
				"parts": "PartnerStory-1072.json",
				"part_names": [
					"ジレンマ",
					"応援"
				]
			},
			{
				"name": "Dragon Jade·Kira",
				"parts": "PartnerStory-1073.json",
				"part_names": [
					"アイドルになった理由",
					"コーチ役"
				]
			},
			{
				"name": "Seal·Shadow",
				"parts": "PartnerStory-1074.json",
				"part_names": [
					"初心",
					"プロデューサーいじめ"
				]
			},
			{
				"name": "Einherjar·Shadow",
				"parts": "PartnerStory-1075.json",
				"part_names": [
					"酒場放浪",
					"我らが戦場"
				]
			},
			{
				"name": "Toreador·Shadow",
				"parts": "PartnerStory-1076.json",
				"part_names": [
					"美声",
					"デザイナー"
				]
			},
			{
				"name": "Baskerville·Shadow",
				"parts": "PartnerStory-1077.json",
				"part_names": [
					"ラッパー",
					"機を見てサボる"
				]
			},
			{
				"name": "Vader·Shadow",
				"parts": "PartnerStory-1078.json",
				"part_names": [
					"個性派",
					"バランス"
				]
			},
			{
				"name": "Night Manatsu·Shadow",
				"parts": "PartnerStory-1079.json",
				"part_names": [
					"厳しい練習",
					"花火の海"
				]
			},
			{
				"name": "Darpel",
				"parts": "PartnerStory-1080.json",
				"part_names": [
					"能力",
					"傘おばけ",
					"浪人",
					"決断",
					"墓"
				]
			},
			{
				"name": "Whitessom",
				"parts": "PartnerStory-1081.json",
				"part_names": [
					"伊豆の名家",
					"継承",
					"婚約",
					"家出",
					"伝聞"
				]
			},
			{
				"name": "Nightmare·Apocalypse",
				"parts": "PartnerStory-1085.json",
				"part_names": [
					"影",
					"事の起こり"
				]
			},
			{
				"name": "Yone",
				"parts": "PartnerStory-1091.json",
				"part_names": [
					"危険な兵器",
					"破壊的な視線",
					"孤独の源",
					"近づきたい者"
				]
			}
		]
	})
#sys.exit(0)



"""with open("../avgtxt/"+fName,'wb') as f:
	f.write(JSON.dumps(parts, sort_keys=False, indent='\t', separators=(',', ': '), ensure_ascii=False).encode('utf8'))
	print("Generated "+fName)"""

#Grouped extdata goes here


if EXPORT_EXTDATA:

	groupedExtData = []
	with open("GGZ Cutscene Interpreter Database - Sheet1.tsv",'r') as f:
		i=0
		for l in f.readlines():
			if i==0: #Skip header
				i+=1
				continue
			sl = l.split("\t")

			name = sl[0]
			start = utils.intTryParse(sl[1])
			end = utils.intTryParse(sl[2],-999)

			if start <= end:
				groupedExtData.append(
					writeAndReturnPart3(
						start,end,name
					)
				)
			else:
				printError("Entry did not have proper start & end.")
				printError(l)
			i+=1

	story['event'].append({
		"name":"Stuff...",
		"episodes":groupedExtData
	})

	#And now for whatever's left... I guess...
	unknownExtData = []
	lastPart = 0
	for i in unconvertedLines_Ext.keys():
		lastPart=max(lastPart,i)
	#This is grouped by 10, so last part of 4300 means 430 loop iterations
	for i in range(0,int(lastPart/10)+1):
		parts = {}
		for j in range(i*10,i*10+10):
			if j in unconvertedLines_Ext:
				linesToConvert = unconvertedLines_Ext[j]
				partAlreadyExists=False
				"""for line in linesToConvert:
					#print(line[3])
					if line[3] != "0" and int(line[3][4:]) in allUsedLinesSoFar:
						partAlreadyExists=True
						print("skipped "+str(j))
						break"""
				if partAlreadyExists==False:
					parts[j]=convertPart(unconvertedLines_Ext,j,colMap_Ext)
			else:
				print("No DialogueID "+str(j))
		print(parts.keys())
		
		if parts: #Do not add empty data
			fName = "StoryExtData-"+str(i)+'.json'
			unknownExtData.append(writeAndReturnPart(
				parts,
				"Parts "+str(i*10)+"-"+str(i*10+9),
				fName,
				list(parts.keys())
			))

	story['event'].append({
		"name":"Unknown ExtData",
		"episodes":unknownExtData
	})

	storyChoiceData:Dict[int,StoryChoiceData] = {}
	with open("GameData/StoryChoiceData.tsv",'r') as f:
		f.readline()
		f.readline()
		f.readline()
		f.readline()
		while True:
			l = f.readline()
			if not l.strip():
				break
			t=l.split("\t")
			storyChoiceData[int(t[0])]=StoryChoiceData(t,True)

	unknownStoryV2Data:List[Episode] = []
	
	lastPart = 0
	#LAST_PUBLIC_PART = 12285
	LAST_PUBLIC_PART = 999999
	for i in unconvertedLines_SDataV2.keys():
		lastPart=max(lastPart,i)
	print("Got last part "+str(lastPart))

	for i in range(1000,int(lastPart/10)+1): #Because of the 10 grouping, start at 1000 instead of 10000
		parts:Dict[int,list] = {}
		for j in range(i*10,i*10+10):
			if j in unconvertedLines_SDataV2:
				linesToConvert = unconvertedLines_SDataV2[j]
				#partAlreadyExists=False
				#if partAlreadyExists==False:
				parts[j]=convertPart(unconvertedLines_SDataV2,j,colMap_SDataV2,StoryDataType.V2,storyChoiceData)
				if j > LAST_PUBLIC_PART:
					parts[j] = encryptPart(parts[j])
			else:
				print("No DialogueID "+str(j)+" (Not an error, mhy skipped this ID)")
		print(parts.keys())
		
		if parts: #Do not add empty data
			fName = "StoryV2Data-"+str(i)+'.json'
			unknownStoryV2Data.append(writeAndReturnPart(
				parts,
				"Parts "+str(i*10)+"-"+str(i*10+9),
				fName,
				list(parts.keys())
			))
			part_names = list(parts.keys())
			for pn in range(len(part_names)):
				for c in storyChoiceData.values():
					#print(c.Choice1Story)
					for ii in range(len(c.ChoiceStory)):
						if c.ChoiceStory[ii]==part_names[pn]:
							#print(str(part_names[pn])+" == "+str(c.Choice1Story))
							unknownStoryV2Data[-1]['part_names'][pn]="If choice "+str(ii+1)+" was picked:" #type:ignore
		else:
			printWarn("No parts lol")
	story['event'].append({
		"name":"Unknown StoryV2Data",
		"episodes":unknownStoryV2Data
	})

	story['main'].append({
		"name":"God's Eternal Sin",
		"episodes":[
			writeAndReturnPart2(10016,10019,"Part 1"),
			writeAndReturnPart2(10020,10029,"Part 2"),
			writeAndReturnPart2(10030,10039,"Part 3"),
			writeAndReturnPart2(10040,10049,"Part 4"),
			writeAndReturnPart2(10050,10052,"Part 5"),
			writeAndReturnPart2(10001,10004,"Part 6"),
			writeAndReturnPart2(10053,10055,"Part 7")
		]
	})

	story['main'].append({
		"name":"Honkai Academy (WIP)",
		"episodes":[
			writeAndReturnPart2(10459,10470,"Chapter 0.1","HonkaiAcademy-ch01.json"),
			writeAndReturnPart2(10484,10552,"Chapter 0.2","HonkaiAcademy-ch02.json"),
			writeAndReturnPart2(10554,10568,"Chapter 0.3","HonkaiAcademy-ch03.json"),
			writeAndReturnPart2(10590,10739,"Chapter 1","HonkaiAcademy-ch1.json"),
			writeAndReturnPart2(11351,11802,"Chapter 2","HonkaiAcademy-ch2.json")
		],
		"color":"darkgoldenrod"
	})

	unknownStoryMainData = []
	lastPart = 0
	for i in unconvertedLines_Main.keys():
		lastPart=max(lastPart,i)
	for i in range(0,int(lastPart/10)+1):
		parts = {}
		for j in range(i*10,i*10+10):
			if j in unconvertedLines_Main:
				linesToConvert = unconvertedLines_Main[j]
				partAlreadyExists=False
				if partAlreadyExists==False:
					parts[j]=convertPart(unconvertedLines_Main,j,colMap_Main)
			else:
				print("No DialogueID "+str(j))
		print(parts.keys())
		
		if parts: #Do not add empty data
			fName = "StoryMainData-"+str(i)+'.json'
			unknownStoryMainData.append(writeAndReturnPart(
				parts,
				"Parts "+str(i*10)+"-"+str(i*10+9),
				fName,
				list(parts.keys())
			))

	story['event'].append({
		"name":"Unknown StoryMainData",
		"episodes":unknownStoryMainData
	})

	unknownSubData = []
	lastPart = 0
	for i in unconvertedLines_Sub.keys():
		lastPart=max(lastPart,i)
	for i in range(0,int(lastPart/10)+1):
		parts = {}
		for j in range(i*10,i*10+10):
			if j in unconvertedLines_Sub:
				parts[j]=convertPart(unconvertedLines_Sub,j,colMap_sub)
			else:
				print("No DialogueID "+str(j))
		print(parts.keys())
		
		if parts: #Do not add empty data
			fName = "StorySubData-"+str(i)+'.json'
			unknownSubData.append(writeAndReturnPart(
				parts,
				"Parts "+str(i*10)+"-"+str(i*10+9),
				fName,
				list(parts.keys())
			))
	story['event'].append({
		"name":"Unknown SubData",
		"episodes":unknownSubData
	})


	story['event'].append({
		"name":"World Bosses",
		"episodes":[
			writeAndReturnPart3(1680,1685,"Sakura World Boss?"),
			writeAndReturnPart3(1686,1691,"Kaguya World Boss?"),
			writeAndReturnPart3(1692,1695,"Chloe World Boss?"),
			writeAndReturnPart3(1696,1700,"Kira World Boss?"),
			writeAndReturnPart3(1749,1754,"Kaguya (Unknown Data)"),
			writeAndReturnPart3(1770,1775,"Kira (Unknown Data)"),
			writeAndReturnPart3(1776,1781,"Chloe (Unknown Data)"),
			writeAndReturnPart3(1865,1870,"Delta, no not the pink one"),
		]
	})
	story['event'].append({
		"name":"Haunted Mansion",
		"episodes":[
			writeAndReturnPart3(89,89,"Introduction"),
			writeAndReturnPart3(90,90,"Ghost Girl"),
			writeAndReturnPart3(99,101,"Haunted Mansion S1"),
			writeAndReturnPart3(102,103,"Haunted Mansion S2"),
			writeAndReturnPart3(144,149,"Haunted Mansion S2 cont."),
			writeAndReturnPart3(150,153,"Haunted Mansion S3"),
			#writeAndReturnPart3(1776,1781,"Chloe (Unknown Data)"),
		]
	})



					

	#Convert StoryInsideData
	parts = {}
	for j in range(0,11):
		if j in unconvertedLines_Inside:
			parts[j]=convertPart(unconvertedLines_Inside,j,colMap_Inside)
		else:
			print("No DialogueID "+str(j))

	fName = "StoryInsideData.json"
	story['event'].append({
		"name":"InsideData (Removed in 9.0+)",
		"episodes":[
			writeAndReturnPart(
				parts,
				"Parts 0-10",
				"storyinsidedata.json"
			)
		]
	})



#sys.exit(0)

#HG2 x GFL
parts = {j:convertPart(unconvertedLines_Ext,j,colMap_Ext) for j in range(772,782+1)}

with open("../avgtxt/hg2-gfl-old.json",'wb') as f:
	f.write(JSON.dumps(parts, sort_keys=False, indent='\t', separators=(',', ': '), ensure_ascii=False).encode('utf8'))

story['crossover'].append({
	"name":"Houkai Gakuen 2nd x Girls' Frontline",
	"name_short":"HG2 x GFL",
	"episodes":[
		{
			"name":"Full Episode",
			"parts":"hg2-gfl-old.json"
		}
	]
})
story['crossover'].append({
	"name":"GGZ x HI3: Herrscher of Sentience",
	"name_short":"GGZ x HI3: HoS",
	"episodes":[
		writeAndReturnPart3(3760,3769,"Part 1","ggz-hi3-hos-1.json"),
		writeAndReturnPart3(3770,3773,"Part 2","ggz-hi3-hos-2.json"),
	]
})
story['crossover'].append({
	"name":"GGZ x HI3: Herrscher of Reason",
	"name_short":"GGZ x HI3: HoR",
	"episodes":[
		writeAndReturnPart3(2927,2936,"Full Episode","ggz-hi3-hor.json")
	]
})

story['crossover'].append({
	"name":"GGZ x HI3: Ai Chan",
	#"name_short":"GGZ x HI3: Ai Chan",
	"episodes":[
		writeAndReturnPart3(1356,1361,"Full Episode","ggz-hi3-aic-1.json"),
	]
})
story['crossover'].append({
	"name":"Hyperdimension Neptunia",
	"episodes":[
		writeAndReturnPart(
			{j:convertPart(unconvertedLines_Ext,j,colMap_Ext) for j in range(2057,2070)},
			"Hyperdimension Neptunia Crossover",
			"ExtData-2057-2069.json"
		),
		writeAndReturnPart(
			{j:convertPart(unconvertedLines_Ext,j,colMap_Ext) for j in range(2497,2524)},
			"Hyperdimension Neptunia Crossover 2",
			"ExtData-2497-2523.json"
		),
	]
})
story['crossover'].append({
	"name":"Date A Live crossover (Incomplete?)",
	"episodes":[
		writeAndReturnPart3(1909,1920,"Date A Live crossover"),
	]
})



#This runs at the end!
routing = {}
for section in story:
	numChapters = len(story[section])
	for i in range(numChapters):
		numEpisodes = len(story[section][i]['episodes'])
		for j in range(numEpisodes):
			thisEpisode=story[section][i]['episodes'][j]
			routing[thisEpisode['parts']]=section+"-"+str(i)+"-"+str(j)

with open('../chapterDatabase.json','wb') as f:
	f.write(JSON.dumps({'story':story,'routing':routing}, sort_keys=False, indent='\t', separators=(',', ': '), ensure_ascii=False).encode('utf8'))
	print("Generated chapterDatabase.json")
	
