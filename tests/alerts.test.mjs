import test from 'node:test';import assert from 'node:assert/strict';
import {eligibleEvents} from '../src/scripts/alerts.mjs';
import {updateScope,relatedRecords,publishedDay,dateBounds} from '../src/scripts/model.mjs';
test('browser opt-in, channel, importance, seen and baseline gates',()=>{
 const e={event_id:'e',observed:'2026-12-23T12:00:00Z',channel:'Measurement',importance:'High'};
 const pref={enabled:true,since:'2026-12-23T11:00:00Z',channel:'Measurement',importance:'high'};
 assert.equal(eligibleEvents([e],pref,new Set()).length,1);
 assert.equal(eligibleEvents([e],pref,new Set(['e'])).length,0);
 assert.equal(eligibleEvents([e],{...pref,enabled:false},new Set()).length,0);
 assert.equal(eligibleEvents([e],{...pref,channel:'Organic SEO'},new Set()).length,0);
 assert.equal(eligibleEvents([e],{...pref,since:'2026-12-23T12:00:00Z'},new Set()).length,0);
});
test('AI Search includes only explicitly AI-tagged measurement beside organic',()=>{
 const r=[{id:1,channel:'Organic SEO',topics:['AI Search']},{id:2,channel:'Measurement',topics:['AI Search']},{id:3,channel:'Measurement',topics:['Measurement']},{id:4,channel:'Paid media',topics:['AI Search']}];
 assert.deepEqual(updateScope(r,'ai','AI Search').map(x=>x.id),[1,2]);
});
test('related links outrank generic topics',()=>{
 const r={id:1,title:'Canonical guidance',topics:['Search','Technical SEO'],url:'https://developers.google.com/search/canonical',related:['https://developers.google.com/search/canonical-guide'],channel:'Organic SEO',date:'2026-12-01'};
 const generic={...r,id:2,title:'Search overview',url:'https://developers.google.com/search/overview',related:[],topics:['Search']};
 const exact={...r,id:3,title:'Canonical tag guidance',url:r.related[0],related:[]};
 assert.deepEqual(relatedRecords(r,[generic,exact]).map(x=>x.record.id),[3]);
});
test('week label and overlapping range are explicit',()=>{
 assert.match(publishedDay({date:'2026-12-21',date_precision:'week'}),/Week of/);
 assert.deepEqual(dateBounds('2026-12-21','week'),['2026-12-21','2026-12-27']);
});
