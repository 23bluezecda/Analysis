#!/usr/bin/env python3
import os
import json
from typing import List,Union,Dict,Any
from BuildSpeakerPortraitDatabase import StoryFigureSettingDataStruct
import sys
import utils
			
#PosterID	FigureID	Type	PersonatedMaxIntimacy	PosterName	TalkList	facelist	cvlist	height	threesize	seriesname	description	brithday	hobby	FirstSightDialogue	SeriesID	Live2D	Group	GroupName	IsOpen	BackGround	DialogueX	DialogueY	isPDAS	IsEntry	PartsNum
class PartnerPosterData():
	def __init__(self, info:List[str],textMap:Dict[int,List[str]],storyFigueSettingData:Union[Dict[int,StoryFigureSettingDataStruct],None]=None):
		#print("Attempting to parse "+str(info))
		notApplicable = ["N/A","N/A","N/A","N/A","N/A"]
		
		self.PosterID=int(info[0])
		self.PortraitID=int(info[1])
		if storyFigueSettingData:
			if self.PortraitID in storyFigueSettingData:
				self.PortraitFile:str=storyFigueSettingData[self.PortraitID].ImagePath.replace("Partner",'partner')
			else:
				print("Portrait ID "+str(self.PortraitID)+" missing from DB.")
				#self.PortraitFile=""
		self.Type=int(info[2])
		self.PersonatedMaxIntimacy=int(info[3])
		self.NameTextID=int(info[4])
		self.Name=textMap[self.NameTextID][:3]
		# The [:-1] is to cut off the ; at the end of the list of the values.
		self.TalkListTextIDs = []
		self.TalkList = []
		for a in info[5].split(";")[:-1]:
			b = int(a)
			if b==206167: #This is a placeholder, do not add it!
				continue
			self.TalkListTextIDs.append(b)
			if b in textMap:
				self.TalkList.append(textMap[b])
			else:
				self.TalkList.append([a+" (Missing from TextMap)"])
		#self.TalkList= [textMap[int(a)] for a in info[5].split(';')[:-1]]
		self.FaceList = [int(a) for a in info[6].split(';')[:-1]]
		if ';' in info[7]:
			self.cvList = [int(a) for a in info[7].split(';')[:-1]]
		else:
			self.cvList=[0]
		self.Height:str = info[8]
		self.ThreeSizes:str = info[9]
		if utils.RepresentsInt(info[10]):
			self.WeightTextID = int(info[10])
			self.Weight:List[str] = textMap[int(info[10])] #Not sure why this is called SeriesName in the tsv but it's weight
		else:
			self.WeightTextID = 0
			self.Weight:List[str] = notApplicable
		self.DescriptionTextID = int(info[11])
		self.Description = textMap[int(info[11])][:3]
		self.Birthday:str=info[12]
		if utils.RepresentsInt(info[13]):
			self.HobbyTextID = int(info[13])
			self.Hobby=textMap[int(info[13])][:3]
		else:
			self.HobbyTextID = 0
			self.Hobby=notApplicable
		self.FirstSightDialogueTextID = int(info[14])
		self.FirstSightDialogue=textMap[int(info[14])][:3]

		
		self.MainMenuTalk:Dict[str,Dict[str,Any]] = {}
		#The database where these are supposed to be stored can't be found,
		#so find the next closest thing
		for n in range(82927,84405):
			if n==self.NameTextID or n==self.HobbyTextID or n==self.WeightTextID or n==self.DescriptionTextID:
				continue
			textMap_items = textMap[n]
			#print(textMap_items)
			foundChar:str = ""
			for j in range(4):
				if textMap_items[j] and str(self.PortraitID) in textMap_items[j]:
					foundChar=textMap_items[j]
					break
			if foundChar:
				#print(textMap_items)
				tmp_items =textMap_items[:3]
				if len(textMap_items) > utils.TEXTMAP_COLUMNS.MTL_CN and not tmp_items[utils.TEXTMAP_COLUMNS.ENGLISH] and textMap_items[utils.TEXTMAP_COLUMNS.MTL_CN]:
					tmp_items[utils.TEXTMAP_COLUMNS.ENGLISH]=textMap_items[utils.TEXTMAP_COLUMNS.MTL_CN]
				print(f"Found motion for {self.PortraitID}: {foundChar}")
				self.MainMenuTalk[foundChar] = {
					"TextID":n,
					"Text":tmp_items
				}

		live2dTalk = os.path.join("GameData","Live2D",f"{self.PortraitID}.model3.json")
		#print(live2dTalk)
		if os.path.exists(live2dTalk):
			print("Found home screen lines for "+str(self.PortraitID))
			with open(live2dTalk,'r') as f:
				r = json.load(f)
				tmp_live2d:Dict[str,list] = r['FileReferences']['Motions']
				for m in tmp_live2d:
					if "text" in tmp_live2d[m][0] or "TalkText" in tmp_live2d[m][0]:
						self.MainMenuTalk[m] = tmp_live2d[m][0]
						#print(self.Live2DTalk[m])
						if "TalkText" in self.MainMenuTalk[m]:
							self.MainMenuTalk[m]["TextID"] = self.MainMenuTalk[m].pop("TalkText")
						else:
							self.MainMenuTalk[m]["TextID"] = self.MainMenuTalk[m].pop("text")
						self.MainMenuTalk[m]["Text"]=textMap[self.MainMenuTalk[m]["TextID"]]

		

	
	def __str__(self):
		#print("Poster
		print(vars(self))
		
	def getTable(self):
		d = vars(self).copy()
		del d['PosterID']
		return d
		#return vars(self)
	"""def getTSV(self):
		s = ""
		d = vars(self)
		for v in d:
			if isinstance(d[v],list):
				s+="
			#s+=str("""

class PartnerStoryHeadData():
	def __init__(self,tsv:List[str],textMap:Dict[int,List[str]]) -> None:
		self.StoryID=int(tsv[0])
		#BackgroundID is never used
		self.Title:List[str]=textMap[int(tsv[2])] #For short stories (usually 1 paragraph, NOT the full cutscenes)
		self.ShortStory:List[str]=textMap[int(tsv[3])] #The short story
		self.Poster=int(tsv[4]) #ID of the 'poster', refers to ID in PartnerPosterData
		self.StoryOrder=int(tsv[5]) #IntimacyRequire, but stories are sorted by intimacy
		pass

	def __str__(self)->str:
		return str(vars(self))

if __name__=='__main__':
	USE_EXTERNAL_DATABASES=False

	print("Plz wait, loading all text!")
	textMap:Dict[int,List[str]] = utils.load_textmap(True,True,True,False)
	
				
	storyFigueSettingData:Dict[int,StoryFigureSettingDataStruct] = None #type: ignore
	if USE_EXTERNAL_DATABASES==False:
		storyFigueSettingData = {}
		with open("GameData/StoryFigueSettingData.tsv",'r') as f:
			f.readline() # skip first four lines, I don't know why they're here
			f.readline()
			f.readline()
			f.readline()
			while True:
				line = f.readline()
				if not line:
					break
				info=line.split('\t')
				storyFigueSettingData[int(info[0])]=StoryFigureSettingDataStruct(info)

	#Indexed by poster ID, a list of stories.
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

	print(partnerStoryHeadData[120])
	#sys.exit(-1)
	newData={}
	with open("GameData/PartnerPosterData.tsv",'r') as f:
		f.readline()
		while True:
			line = f.readline()
			if not line:
				break
			info=line.split('\t')
			
			data = PartnerPosterData(info,textMap,storyFigueSettingData)
			newData[data.PosterID]=data.getTable()
			if data.PosterID in partnerStoryHeadData:
				#newData[data.PosterID].
				stories = []
				for st in partnerStoryHeadData[data.PosterID]:
					stories.append({
						'sortOrder':st.StoryOrder,
						'title':st.Title,
						'story':st.ShortStory
					})
				newData[data.PosterID]["stories"]=stories

			#print(data.getTable())
			#break
	#print(newData[749])
	with open('biographies.json','wb') as f:
		f.write(json.dumps(newData, sort_keys=False, indent='\t', separators=(',', ': '), ensure_ascii=False).encode('utf8'))
		print("Generated biographies.json")
	with open("../biographies.js",'wb') as f:
		f.write("data = ".encode())
		f.write(json.dumps(newData, sort_keys=False, indent='\t', separators=(',', ': '), ensure_ascii=False).encode('utf8'))
		print("Generated biographies.js")