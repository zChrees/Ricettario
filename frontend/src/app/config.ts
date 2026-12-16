import { environment } from '../environments/environment';

// Gli indirizzi delle API in un posto solo (giorno 7). Arrivano
// dall'environment (giorno 9): con ng serve e con ng build possono essere
// diversi, senza toccare i servizi.
// Sono DUE perche' il backend e' diviso in due servizi:
//   FastAPI legge (porta 8000), Flask scrive (porta 5000).
export const API_LETTURE = environment.apiLetture;
export const API_SCRITTURE = environment.apiScritture;
