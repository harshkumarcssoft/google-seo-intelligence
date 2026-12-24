import test from 'node:test';
import assert from 'node:assert/strict';
import {filterRecords,monthSeries,esc,safeUrl,toCsv} from '../src/scripts/model.mjs';
const records=[
 {id:'1',title:'Core update',date:'2026-12-10T00:00:00Z',kind:'algorithm',topics:['Algorithm'],source:'status',status:'Completed',url:'https://status.search.google.com/',verification:'Official Google'},
 {id:'2',title:'AI Mode guidance',date:'2026-11-11T00:00:00Z',kind:'documentation',topics:['AI Search','Search'],source:'docs',status:'Published',url:'https://developers.google.com/search/updates',verification:'Official Google'},
 {id:'3',title:'=formula',date:'2026-12-01T00:00:00Z',kind:'announcement',topics:['Search'],source:'blog',status:'Published',url:'https://developers.google.com/search/blog',verification:'Official Google'}
];
test('search and topic filtering',()=>assert.deepEqual(filterRecords(records,{q:'ai guidance',topic:'Search'}).map(r=>r.id),['2']));
test('sort, date and status filters',()=>assert.deepEqual(filterRecords(records,{from:'2026-12-01',status:'Completed'}).map(r=>r.id),['1']));
test('UTC month grouping',()=>assert.deepEqual(monthSeries(records,'2026-12-23T00:00:00Z',2).map(m=>m.total),[1,2]));
test('HTML escaping and URL schemes',()=>{assert.equal(esc('<script>'), '&lt;script&gt;');assert.equal(safeUrl('javascript:alert(1)'),'#');});
test('CSV protects formulas',()=>assert.match(toCsv(records),/"'=formula"/));
test('month-only records overlap bounded day filter, no fabricated day',async()=>{const {day,dateBounds,exactPeriod}=await import('../src/scripts/model.mjs');const r={id:'m',date:'2005-08',topics:['Search'],title:'Historical',kind:'announcement'};assert.equal(day(r.date),'Aug 2005 (month only)');assert.deepEqual(dateBounds(r.date),['2005-08-01','2005-08-31']);assert.equal(filterRecords([r],{from:'2005-08-10',to:'2005-08-12'}).length,1);assert.equal(exactPeriod([r],'2005-08-31',30).length,0)});
test('paid media channel distinct from organic',()=>assert.equal(filterRecords([{...records[0],channel:'Organic SEO'},{...records[1],channel:'Paid media'}],{channel:'Paid media'}).length,1));
test('CSV includes provenance columns',()=>assert.match(toCsv(records),/Start notice timestamp/));
