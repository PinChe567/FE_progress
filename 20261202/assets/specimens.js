'use strict';
const specimenCatalog = FEData["sample-catalog"];

function specimenId(date, number) {
  const key = date + '-' + number;
  if (!Object.hasOwn(specimenCatalog.flies, key)) throw new Error('Missing specimen ' + key);
  return specimenCatalog.flies[key];
}

function specimenLabel(date, number) {
  const id = specimenId(date, number);
  return specimenCatalog.flyOperators[id] ? id + '（學弟操作）' : id;
}

function sessionLabelFor(s) {
  const id = specimenId(s.date, s.sid);
  return specimenCatalog.operators[s.date + '|' + s.test] ? id + '（學弟操作）' : id;
}

function walkingPair(trial) {
  return trial.paired && ['on', 'off'].every(stage => {
    const w = trial.win[stage];
    return w.valid >= 18 && w.walkS >= 3 && Number.isFinite(w.Rwalk);
  });
}
