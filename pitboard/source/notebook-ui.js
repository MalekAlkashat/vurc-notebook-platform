function correctLog(id) {
 const entry = state.logs.find(item => item.id === id);
 if(!entry || !(ownerAccess || chosen && me === entry.actor))return;
 openbox('Correct entry',
  notice('The original entry and previous versions remain in the notebook source history.') +
  field('Work date',inp('date',entry.date_unknown?'':entry.date,'date','required max="' + today() + '"')) +
  field('What did you personally do?',ta('note',entry.note,'','required maxlength="4000"')) +
  field('Decision and alternatives',ta('why',entry.why)) +
  field('Test and result',ta('test',entry.test)) +
  field('Next step',ta('next',entry.next)) +
  field('Reason for the correction',ta('reason','','What was missing or incorrect?','required maxlength="600"')),
  'Save correction', data => commit('correctLog',{...data,id})
 );
}
