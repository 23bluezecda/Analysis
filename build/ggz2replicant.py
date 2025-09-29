#!/usr/bin/env python3.10
import json
import sys
import re
from typing import List, Any, Dict,Tuple
from utils import printWarn, get_cg_remap, TEXTMAP_COLUMNS

if len(sys.argv) < 3:
	print("usage: "+sys.argv[0]+" <file.json> <part number> <output filename>")
	sys.exit(1)

database:dict = {}
with open("../database.json",'r') as f:
	database=json.loads(f.read())

langs = {
	"zh":2,
	"ja":3,
	"pt":6
}

cg_remap = get_cg_remap(True)


def getStringNoNone(tmp_txt:str) -> str:
	#print(f"Col {textmap_lang_col} = {tmp_txt}")
	if not tmp_txt or type(tmp_txt) != str:
		return ""
	
	tmp_txt = tmp_txt.strip().replace("<i>","[i]").replace("</i>","[/i]").replace("//n","\\n")
	#cut off optional alpha values (.*?), godot engine does not support them. *? is lazy quantifier so match first > instead of last
	#This regex is searching for strings like "<color=#a3f7fcff>", then matching only the "color=a3f7fc" part
	tmp_txt = re.sub(r"<(color=#.{6}).*?>",r"[\1]",tmp_txt)
	tmp_txt = tmp_txt.replace("</color>","[/color]").replace("#n","\\n")
	return tmp_txt

#BEHOLD, OVERENGINEERED GARBAGE
#Because we opted to separate each translation into its own file
#and now the message needs its own structure
#all you really need to know is the array is structured like
# ['msg', message, translation note, comment, etc]
# The interpreter will only read the first three elements of the array, so you can put anything you want afterwards.
#class message():

def convertCutscene(chapterFull:Dict[str,list[list]], toConvert:str, recursiveConvert:bool=True)->str:
	cutscene=chapterFull[toConvert]
	output = ""
	#outputAdditional:List[str] = [""]*5

	lastPortraits = []
	for i in range(len(cutscene)):
		cmnd=cutscene[i]
		if cmnd[0]=="portraits": #Format is PORTRAIT,EXPRESSION,DIM

			#For some reason, kiana's very first portrait doesn't have expression types.
			#This needs to be fixed for RepliCant since it handles character tweens
			#by checking for different portraits.
			for i in range(1,len(cmnd)):
				match cmnd[i][0]:
					case 102:
						cmnd[i] = [101,1,cmnd[i][2]]
					case 103:
						cmnd[i] = [101,2,cmnd[i][2]]
					case 104:
						cmnd[i] = [101,3,cmnd[i][2]]
					case 108:
						cmnd[i] = [101,4,cmnd[i][2]]
					case 109:
						cmnd[i] = [101,5,cmnd[i][2]]
					#Fix Mei portraits...
					case 202:
						cmnd[i] = [201,1,cmnd[i][2]]
					case 203:
						cmnd[i] = [201,2,cmnd[i][2]]
					
			a = [] #List of portraits
			b = [] #list of emotes
			if cmnd[1][0]>-1:
				a.append(str(cmnd[1][0]))
				b.append(str(cmnd[1][1]))
			if cmnd[2][0]>-1:
				a.append(str(cmnd[2][0]))
				b.append(str(cmnd[2][1]))
			if len(a) > 0:
				if a != lastPortraits:
					output+="\nportraits\t"+"\t".join(a)
					lastPortraits=a
				for i in range(len(b)):
					output+="\nemote\t"+a[i]+"\t"+b[i]
		elif cmnd[0]=="msg":
			if cmnd[1] <= 0:
				output+="\nnop\t(Empty message)"
				continue
			tmp_msg = '\nmsg\t'+str(cmnd[1])+'\t' #cmnd[1] = key
			if cmnd[TEXTMAP_COLUMNS.ENGLISH_RE+2] != None:
				tmp_txt = getStringNoNone(cmnd[TEXTMAP_COLUMNS.ENGLISH_RE+2])
				if "(TN:" in tmp_txt:
					start = tmp_txt.find("(TN:")
					end = tmp_txt.find(")",start)
					tmp_msg+=tmp_txt[0:start]+tmp_txt[end+1:] #Append message
					output+="\ntn\t0\t"+tmp_txt[start+5:end] #Append TL note
				else:
					tmp_msg+=str(tmp_txt)
			elif len(cmnd) > 2:
				for c in [TEXTMAP_COLUMNS.ENGLISH, TEXTMAP_COLUMNS.MTL_JA, TEXTMAP_COLUMNS.MTL_CN, TEXTMAP_COLUMNS.CHINESE]:
					if c+2 < len(cmnd) and cmnd[c+2]:
						tmp_msg+=getStringNoNone(cmnd[c+2])
						break
				#if cmnd[TEXTMAP_COLUMNS.ENGLISH+2]==None: #Fall back to CN
				#	tmp_msg+=cmnd[TEXTMAP_COLUMNS.CHINESE+2]
				#else:
				#	#print(cmnd)
				#	tmp_msg+=cmnd[TEXTMAP_COLUMNS.ENGLISH+2]
			else:
				print("Error: Empty message encountered.")
				print(cmnd)
				break
			for lang in langs:
				col = langs[lang]+1  #+1 because idx 0 is the msg command
				msg = "NONE"
				if col < len(cmnd) and cmnd[col] is not None:
					msg = getStringNoNone(cmnd[col])
				tmp_msg+="\t"+ msg
			output+=tmp_msg
			# tmp_msg:List[str] = ['msg','','','[GGZID='+str(cmnd[1])+']'] #index 3 is comment tag, this will be filled with ggz text IDs just in case it's needed in the future.
			# if cmnd[5]!=None:
			# 	tmp_txt = str(cmnd[5].replace("//n","\\n"))
			# 	if "(TN:" in tmp_txt:
			# 		start = tmp_txt.find("(TN:")
			# 		end = tmp_txt.find(")",start)
			# 		tmp_msg[1]=tmp_txt[0:start]+tmp_txt[end+1:] #Append message
			# 		tmp_msg[2]=tmp_txt[start+5:end] #Append TL note
			# 	else:
			# 		tmp_msg[1]=str(tmp_txt)
			# else:
			# 	tmp_msg[1]=cmnd[2]
			
			# output+="\n"+"\t".join(tmp_msg)

			# for col in langs:
			# 	outputAdditional[langs[col]]+="\nmsg\t"+cmnd[langs[col]+1] #+1 because idx 0 is the msg command
			
		elif cmnd[0]=="speaker":
			assert database['speakers'][str(cmnd[1])]," No speaker found for speaker ID: "+str(cmnd[1])
			#assert database['speakers'][str(cmnd[1])][0] is not None," English was empty for speaker at ID:"+str(cmnd[1])+" "+str(database['speakers'][str(cmnd[1])])
			speakerNames = database['speakers'][str(cmnd[1])]
			for col in [TEXTMAP_COLUMNS.ENGLISH_RE, TEXTMAP_COLUMNS.ENGLISH, TEXTMAP_COLUMNS.CHINESE]:
				if speakerNames[col]:
					output+="\nspeaker\t"+speakerNames[col]
					break
			#Note that we will ALWAYS use the english speaker because the speaker database uses english speakers as the key.
			#for col in langs:
			#	outputAdditional[langs[col]]+="\nspeaker\t"+database['speakers'][str(cmnd[1])][0]
		elif cmnd[0]=="choice":
			#output+="\n"
			#for col in langs:
			#	outputAdditional[langs[col]]+="\nchoice"

			for choice in cmnd[1:]:
				newChoiceStr = "\nchoice\t"+str(choice[0])+"\t"
				#print(choice)
				#Add EN key
				if choice[TEXTMAP_COLUMNS.ENGLISH_RE+1]!=None:
					newChoiceStr+=choice[TEXTMAP_COLUMNS.ENGLISH_RE+1]
				else:
					newChoiceStr+=choice[TEXTMAP_COLUMNS.ENGLISH+1]


				#Now add other languages
				for lang in langs:
					#sys.exit(1)
					col = langs[lang]
					msg = "NONE"
					if col < len(choice) and choice[col] is not None:
						msg = choice[col]
					#printWarn(lang+": "+msg)
					newChoiceStr+="\t"+msg #+1 because idx 0 is the msg command
				output+=newChoiceStr
			
			#This is where the fun begins
			if i+1 < len(cutscene):
				if cutscene[i+1][1]=="CHOICE_DESTS":
					output+="\ncondjmp_c\tc2dest\t2"
					dests:List[int] = cutscene[i+1][2:]
					for j in range(len(dests)):
						output+="\nlabel\tc"+str(j+1)+"dest"
						#Only recurse if this is the last choice
						output+=convertCutscene(chapterFull, str(dests[j]))
						if j==0:
							output+='\njmp\tend_choices'
					output+='\nlabel\tend_choices'
					lastOpcode = chapterFull[str(dests[-1])][-1]
					if lastOpcode[0]=="nop" and lastOpcode[1]=="RETURN_TO_MAIN_BRANCH":
						output+=convertCutscene(chapterFull, str(lastOpcode[2]))
						#for col in langs:
						#	outputAdditional[langs[col]]+=outputAdd_tmp[langs[col]] #+1 because idx 0 is the msg command
					#print(dests)
				elif cutscene[i+1][1]=="BRIDGED_PART":
					output+=convertCutscene(chapterFull, str(cutscene[i+1][2]))
		elif cmnd[0]=="bg":
			output+="\nbg\t"+cg_remap.get(cmnd[1], cmnd[1]) # syntax is .get(element, fallback if not found)
		elif cmnd[0]=="soundEffect1":
			output+="\nse\t"+cmnd[1]

	return output


def convertMsgOnly(chapterFull:Dict[str,List],toConvert:str)->str:
	cutscene=chapterFull[toConvert]
	output = ""
	for i in range(len(cutscene)):
		cmnd=cutscene[i]
		if cmnd[0]=="msg":
			tmp_msg = '\nmsg\t'+str(cmnd[1])+'\t' #cmnd[1] = key
			if cmnd[5]!=None:
				tmp_txt = str(cmnd[5].replace("//n","\\n"))
				if "(TN:" in tmp_txt:
					start = tmp_txt.find("(TN:")
					end = tmp_txt.find(")",start)
					tmp_msg+=tmp_txt[0:start]+tmp_txt[end+1:] #Append message
					output+="\ntn\t0\t"+tmp_txt[start+5:end] #Append TL note
				else:
					tmp_msg+=str(tmp_txt)
			elif len(tmp_msg) > 2:
				if cmnd[2]==None: #Fall back to CN
					tmp_msg+=cmnd[3] 
				else:
					tmp_msg+=cmnd[2]
			else:
				print("Error: Empty message encountered.")
				print(cmnd)
				break
			for lang in langs:
				col = langs[lang]+1  #+1 because idx 0 is the msg command
				msg = "NONE"
				if col < len(cmnd) and cmnd[col] is not None:
					msg = cmnd[col]
				tmp_msg+="\t"+ msg
			output+=tmp_msg
	return output
			

with open(sys.argv[1],'r') as f:
	chapterFull = json.loads(f.read())
	#cutscene = chapterFull[sys.argv[2]]
	toConvert = sys.argv[2]
	if toConvert == "--msg-only":
		for k in chapterFull.keys():
			outputTxt = "#LANGUAGES\tKEY\tEN\tZH\tJA\tPT" + convertMsgOnly(chapterFull,k)
			print(outputTxt)
	else:
		outputTxt = "#LANGUAGES\tKEY\tEN\tZH\tJA\tPT" + convertCutscene(chapterFull,toConvert)
		print(outputTxt)
	#for l in langs:
	#	print(outputAddit[langs[l]])