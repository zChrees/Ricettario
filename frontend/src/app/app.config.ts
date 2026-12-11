import { registerLocaleData } from '@angular/common';
import { provideHttpClient, withInterceptors } from '@angular/common/http';
import localeIt from '@angular/common/locales/it';
import { ApplicationConfig, LOCALE_ID, provideBrowserGlobalErrorListeners } from '@angular/core';
import { provideRouter, withComponentInputBinding } from '@angular/router';
import { routes } from './app.routes';
import { aggiungiToken } from './interceptors/aggiungi-token';

// numeri e date all'italiana con le pipe (giorno 4): "0,5", "11 dicembre 2026"
registerLocaleData(localeIt);

export const appConfig: ApplicationConfig = {
    providers: [
        provideBrowserGlobalErrorListeners(),
        // withComponentInputBinding: il :id dell'indirizzo arriva come input() (giorno 6)
        provideRouter(routes, withComponentInputBinding()),
        // withInterceptors: ogni richiesta passa da aggiungiToken prima di partire
        provideHttpClient(withInterceptors([aggiungiToken])),
        { provide: LOCALE_ID, useValue: 'it-IT' },
    ],
};
