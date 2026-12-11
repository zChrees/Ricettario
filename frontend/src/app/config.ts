// Gli indirizzi delle API in un posto solo (giorno 7).
// Sono DUE perche' il backend e' diviso in due servizi:
//   FastAPI legge (porta 8000), Flask scrive (porta 5000).
export const API_LETTURE = 'http://localhost:8000';
export const API_SCRITTURE = 'http://localhost:5000/api';
