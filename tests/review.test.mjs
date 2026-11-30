import test from 'node:test';
import assert from 'node:assert/strict';
import {createPacket,validPacket} from '../website/review.js';
const data={source_sha256:'a'.repeat(64),protocol_sha256:'b'.repeat(64),cases:[{id:'PLAIN-1'}]};
const review={id:'PLAIN-1',decision:'inspect',note:'Check ranking'};
test('source-bound reviews round trip without changing data',()=>{const before=JSON.stringify(data);assert.ok(validPacket(JSON.parse(JSON.stringify(createPacket(data,[review]))),data));assert.equal(JSON.stringify(data),before);});
test('stale source and injected fields are rejected',()=>{const packet=createPacket(data,[review]);assert.equal(validPacket({...packet,source_sha256:'c'.repeat(64)},data),false);assert.equal(validPacket({...packet,scores:[]},data),false);assert.equal(validPacket(createPacket(data,[{...review,score:1}]),data),false);});
test('duplicate, unknown and invalid decisions are rejected',()=>{for(const rows of [[review,review],[{...review,id:'unknown'}],[{...review,decision:'approved'}]])assert.equal(validPacket(createPacket(data,rows),data),false);});
test('unicode notes use codepoints and allow an unfinished review',()=>{assert.ok(validPacket(createPacket(data,[{...review,decision:'unreviewed',note:'😀'.repeat(2000)}]),data));assert.equal(validPacket(createPacket(data,[{...review,note:'😀'.repeat(2001)}]),data),false);});
