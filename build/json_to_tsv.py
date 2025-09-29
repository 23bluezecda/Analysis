#!/usr/bin/env python3
#The final form of the cutscene interpreter is converting from tab separated values, to json, back to tab separated values.
#Just kidding.
import json
from utils import TEXTMAP_COLUMNS, RepresentsInt, load_textmap
import sys

language_output_columns = [TEXTMAP_COLUMNS.ENGLISH, TEXTMAP_COLUMNS.ENGLISH_RE]
exportLines:list=[]

# It might be a massive waste of memory, but it's more convenient since
# it merges English and English RE and I only really need one column
textmap = load_textmap(
	merge_retranslation=True,
	load_mtl=True,
	overwrite_empty_english=True
)

parts_start = None
parts_end = None
if len(sys.argv) > 2:
	parts_start = int(sys.argv[1])
	parts_end = int(sys.argv[2])

with open("../chapterDatabase.json",'r') as f:
	db = json.load(f)
	for chapter in db['story']['main']:

		if chapter['name'] != "Reborn Chapter":
			continue

		for ep in chapter['episodes']:
			if parts_start:
				if 'part_names' not in ep:
					continue
				anyValidKeys=False
				for k in ep['part_names']:
					if RepresentsInt(k)==False:
						continue
					if k >= parts_start and k <= parts_end:
						anyValidKeys=True
						break
				if anyValidKeys==False:
					continue
			

			with open('../avgtxt/'+ep['parts'],'r') as iop_f:
				iop = json.load(iop_f)
				for k in iop:
					exportLines.append("### "+k+" ###\n")
					for opcode in iop[k]:
						#print(opcode)
						if opcode[0]=="msg":
							#print(opcode)
							if opcode[1] <= 0:
								continue
							newTSV = str(opcode[1]) #Text ID
							if textmap[opcode[1]][TEXTMAP_COLUMNS.ENGLISH]:
								newTSV += "\t\t"+textmap[opcode[1]][TEXTMAP_COLUMNS.ENGLISH]
							#for lang in language_output_columns:
							#	col = lang+2
							#	newTSV+="\t"+str(opcode[col])

							exportLines.append(newTSV.strip()+'\n')
						# elif opcode[0]=="choice":
						# 	for ci in range(1,len(opcode)):
						# 		#print(opcode)
						# 		thisChoice = opcode[ci]
						# 		#print(thisChoice)
						# 		newTSV = f"C{ci} {thisChoice[LANGUAGE.TEXT_ID.value]}\t{thisChoice[LANGUAGE.ENGLISH.value]}"
						# 		exportLines.append(newTSV.strip()+'\n')
						# 	pass

#Because excel is garbage and requires UTF-8 BOM
with open("dialogue_2.tsv",'w',encoding='utf-8-sig') as f:
	f.writelines(exportLines)
#for l in exportLines:
#	print(l,end='')