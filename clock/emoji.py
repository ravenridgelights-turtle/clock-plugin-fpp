"""Offline Unicode emoji tokens and small cached color sprites.

The installed player does not need an emoji font or a shaping engine. All
artwork was built ahead of time from the open Noto Color Emoji font.
"""
import json
from functools import lru_cache
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]/'assets/emoji'
META = json.loads((ROOT/'index.json').read_text())
GLYPHS = {''.join(chr(int(c,16)) for c in key.split('-')): value for key,value in META['glyphs'].items()}
TRIE = {}
for text in GLYPHS:
    node = TRIE
    for char in text:
        node = node.setdefault(char, {})
    node[''] = text


def normalize(text):
    return text.replace('\ufe0e','').replace('\ufe0f','')


@lru_cache(maxsize=64)
def tokens(text):
    """Longest sequence match keeps flags, skin tones and joined emoji whole."""
    text = normalize(text)[:6000]
    result, index = [], 0
    while index < len(text):
        node, end, matched = TRIE, index, None
        while end < len(text) and text[end] in node:
            node = node[text[end]]
            end += 1
            if '' in node:
                matched = (node[''], end)
        if matched:
            result.append(matched[0])
            index = matched[1]
        else:
            char = text[index]
            # Invisible selectors/joiners from an unsupported sequence should
            # not turn into visible question marks between its components.
            if char != '\u200d' and not 0xe0020 <= ord(char) <= 0xe007f:
                result.append(char)
            index += 1
    return tuple(result)


@lru_cache(maxsize=64)
def runs(text):
    result, plain = [], []
    for token in tokens(text):
        if token in GLYPHS:
            if plain:
                result.append((''.join(plain), False))
                plain = []
            result.append((token, True))
        else:
            plain.append(token)
    if plain:
        result.append((''.join(plain), False))
    return tuple(result)


def contains(text):
    return any(is_emoji for _,is_emoji in runs(text))


@lru_cache(maxsize=4)
def sheet(index):
    path = ROOT/META['sheets'][index]['file']
    with Image.open(path) as im:
        return im.convert('RGBA')


@lru_cache(maxsize=512)
def sprite(token):
    index, position, _name = GLYPHS[token]
    cell, columns = META['cell'], META['columns']
    x,y = (position%columns)*cell, (position//columns)*cell
    return sheet(index).crop((x,y,x+cell,y+cell))
