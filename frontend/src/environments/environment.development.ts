// Gli indirizzi delle API con ng serve (giorno 9). Angular usa QUESTO file
// con ng serve e environment.ts con ng build: lo scambio e' scritto in
// angular.json ("fileReplacements"), e i servizi non se ne accorgono.
export const environment = {
    apiLetture: 'http://localhost:8000',
    apiScritture: 'http://localhost:5000/api',
};
