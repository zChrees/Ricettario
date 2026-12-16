// Gli indirizzi delle API dopo ng build, con il sito su Apache di XAMPP.
// Per ora sono gli stessi di ng serve: Flask e FastAPI restano accesi su
// questo PC (json-server, nel giorno 9, faceva lo stesso). Con le API su un
// server vero qui andrebbe il suo indirizzo, per esempio https://www.miosito.it.
// ATTENZIONE: niente chiavi segrete qui, finisce tutto nel browser.
export const environment = {
    apiLetture: 'http://localhost:8000',
    apiScritture: 'http://localhost:5000/api',
};
