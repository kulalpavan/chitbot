# -*- coding: utf-8 -*-
from chitapp.service.ai_processor import AIProcessor

processor = AIProcessor()
text = "Hey!Nicetomeetyou.WhatcanIhelpyouwithtoday?"
print("Original:", text)
print("Fixed:", processor.fix_spacing(text))
