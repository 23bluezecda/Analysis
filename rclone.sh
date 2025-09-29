#!/bin/bash
rclone sync --progress --size-only avgtxt sigma:/var/www/ggz/avgtxt
rclone sync --size-only index.html sigma:/var/www/ggz/
rclone sync --size-only database.json sigma:/var/www/ggz/
rclone sync --size-only chapterDatabase.json sigma:/var/www/ggz/
#rclone sync --size-only portraitInformation.json sigma:/var/www/ggz/
#rclone sync --size-only missingPortraits.json sigma:/var/www/ggz/
rclone copy --progress --size-only avgtexture sigma:/var/www/ggz/avgtexture
rclone sync --progress --size-only --copy-links pic sigma:/var/www/ggz/pic
rclone sync --progress --size-only video sigma:/var/www/ggz/video
