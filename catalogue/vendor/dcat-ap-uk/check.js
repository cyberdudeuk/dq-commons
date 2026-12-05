#!/usr/bin/env node
/* Checks records against DCAT-AP-UK with the profile's own validator (validator.js and profile.json, copied unchanged).
   Usage: node catalogue/vendor/dcat-ap-uk/check.js RECORDS.json
   Reads an array of DCAT-AP-UK records and prints, for each, two checks as JSON lines:
     as published: the record as it is (candidates are not designated, so criticalDataAsset is left out)
     if designated: the same record with criticalDataAsset true, which adds the properties the April 2026 guidance makes mandatory
   No network requests. */
'use strict';
const fs = require('fs');
const path = require('path');
const V = require(path.join(__dirname, 'validator.js'));
const P = JSON.parse(fs.readFileSync(path.join(__dirname, 'profile.json'), 'utf8'));

const records = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const out = records.map(function (rec) {
  const res = V.validate(P, rec), lv = V.conformance(P, rec);
  const cda = V.validate(P, Object.assign({}, rec, { criticalDataAsset: 'true' }));
  const errs = function (r) { return r.issues.filter(function (i) { return i.level === 'error'; }); };
  const props = function (list) { return Array.from(new Set(list.map(function (i) { return i.prop || i.rule; }))); };
  const asIs = new Set(props(errs(res)));
  return {
    id: rec.id, ok: res.ok, level: lv.label, score: lv.score,
    missing: props(errs(res)),
    if_designated_also: props(errs(cda)).filter(function (p) { return !asIs.has(p); }),
  };
});
process.stdout.write(JSON.stringify(out) + '\n');
