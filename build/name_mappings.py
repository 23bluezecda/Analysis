#!/usr/bin/env python3.10
import requests
import os
import sys

#EN JA ZH
mappings = """
Kiana	キアナ	琪亚娜
Kiana Kaslana	キアナ·カスラナ	琪亚娜·卡斯兰娜
Mei	芽衣	芽衣
Raiden Mei	雷電芽衣	雷电芽衣
Bronya	ブローニャ	布洛妮娅
Himeko	姫子	姫子
Murata Himeko	無量塔姫子	无量塔姬子
Theresa	テレサ	德丽莎
Theresa Apocalypse	テレサ･アポカリプス	德丽莎·阿波卡利斯
Seele	ゼーレ	希儿
Seele Vollerei	ゼーレ･フェレライ	希儿·芙乐艾
Sin	シン	杏
Sin Mal	シン･マール	杏·玛尔
Houraiji	蓬莱寺	蓬莱寺
Kyuushou	九霄	九霄
Estherine	イザーリン	伊瑟琳
Fu Hua	フカ	符华
Sirin	シーリン	西琳
Ninti	ニンディ	宁蒂
Jhana	ガーナ	迦娜
Cecilia	セシリア	塞西莉亚
Femiris	フェミリス	菲米莉丝
Kallen	カレン	卡莲
Cocolia	カカリア	可可利亚
Yae Sakura	八重桜	八重樱

Karin	カリン	卡琳
Tiara	ティアラ	蒂亚拉
Arkria	アクリア	阿库莉亚

Honkai	崩壊	崩坏
Herrscher	律者	律者
Schicksal	天命	天命
St. Freya High School	聖フレイヤ学園	圣芙蕾雅学园
Senba High School	千羽学園	千羽学园
Anti-Entropy	ネゲントロピー	逆熵
M.E. Corporation	ME社	ME社
Moonlight Throne	月光王座	月光王座
Hyperion	ハイペリオン	休伯利安
Armored Bunny	重装ウサギ	重装小兔
Shigure Kira	時雨綺羅	时雨绮罗
Welt	ヴェルト	瓦尔特
"""

if __name__ == "__main__":
	for lang,col in {"ja":1, "zh":2}.items():
		tsv = ""
		for line in mappings.splitlines():
			if line.startswith("#"):
				continue
			elif "\t" in line:
				splits = line.split("\t")
				tsv+=splits[col]+"\t"+splits[0]+"\n"
		print("==="+lang+"===")
		print(tsv)
		#continue
		#sys.exit(0)
		resp = requests.post(
			"https://api-free.deepl.com/v2/glossaries",
			json = {
				"name":"Honkai-"+lang,
				"source_lang":lang,
				"target_lang":"en",
				"entries":tsv,
				"entries_format":"tsv"
			},
			headers={
				"Authorization":"DeepL-Auth-Key "+os.environ['DEEPL_API_KEY']
			}
		)
		print(resp.text)
		#c6e153d3-bc46-4735-ad3a-f93ad6a55aba
