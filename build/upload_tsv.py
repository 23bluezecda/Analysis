#!/usr/bin/env python3
import sys
import requests
from typing import Dict,Any
from utils import ask_yes_no
iterations = 0

d:Dict[Any,str] = {"LANGUAGE":"en_re"}
with open(sys.argv[1],encoding='utf-8') as f:
	while True:
		l = f.readline()
		if not l:
			break
		l = l.strip()
		if not l:
			continue
		splits = l.split("\t")
		if splits[0]=="0" or splits[0].startswith("#") or len(splits) < 4:
			continue
		if " " in splits[0]:
			splits[0] = splits[0][3:]
		
		#print(splits)
		
		if splits[3]:
			d[int(splits[0])] = splits[3]

		iterations+=1
		#if iterations > 200:
		#	break

print(d)
if ask_yes_no("Do you want to upload?"):
	r=requests.post(
		"http://ggz.amaryllisworks.pw:18880",
		json=d
	)
	print(r.text)