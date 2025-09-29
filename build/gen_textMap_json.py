#!/usr/bin/env python3
import json
from typing import Dict
from utils import TEXTMAP_COLUMNS,load_textmap

#Although JSON does not allow int keys, using int makes it sorted
newJSON:Dict[int,str] = {}

with open("deepl_translations.json",'r') as f:
    deepl = json.load(f)
    tmp = deepl['ja']
    newJSON = {int(k):tmp[k] for k in tmp.keys()}

textMap_aio:Dict[int,list] = load_textmap()

with open("GameData/TextMap_en.tsv",'r') as f:
    f.readline()
    while True:
        line = f.readline()
        if not line:
            break
        line=line.split('\t')
        key = int(line[0])
        value = line[1].strip()
        
        #Skip anything that doesn't need to be translated
        if not value:
            continue
        elif value == textMap_aio[key][TEXTMAP_COLUMNS.JAPANESE]:
            continue
        elif value.lower()!="xxx" and value.lower() != "text" and value != "……":
            newJSON[key]=value

with open("TextMap_retranslated_en_re.json",'r') as f:
    retranslated = json.loads(f.read())
    for k in retranslated:
        tmp_txt = retranslated[k].replace("//n","#n")
        if "(TN:" in tmp_txt:
            start = tmp_txt.find("(TN:")
            end = tmp_txt.rfind(")",start)
            tmp_txt=tmp_txt[0:start]+tmp_txt[end+1:] #Append message
        if not tmp_txt:
            continue
        newJSON[int(k)]=tmp_txt

for k in newJSON:
    newJSON[k] = newJSON[k].replace("\\n","#n") #.replace("#n","\n")

with open('TextMap_en_re_combined.json','wb') as f:
	f.write(json.dumps(newJSON, sort_keys=True, separators=(',', ': '), indent='\t', ensure_ascii=False).encode('utf8'))
	print("Generated TextMap_en_re_combined.json.")
