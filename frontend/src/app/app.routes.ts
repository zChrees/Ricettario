import { Routes } from '@angular/router';
import { loginRichiesto } from './guards/login-richiesto';
import { DettaglioRicetta } from './pages/dettaglio-ricetta/dettaglio-ricetta';
import { FormRicetta } from './pages/form-ricetta/form-ricetta';
import { ListaRicette } from './pages/lista-ricette/lista-ricette';

// La tabella del centralino (giorno 6). Il router la legge dall'alto e si
// ferma alla prima rotta che va bene.
export const routes: Routes = [
    { path: '', redirectTo: 'ricette', pathMatch: 'full' },
    { path: 'ricette', component: ListaRicette, title: 'Ricettario' },
    // 'ricette/nuova' PRIMA di 'ricette/:id': dopo, "nuova" verrebbe preso
    // per un id (giorno 8). canActivate: le guard da superare prima di
    // entrare (giorno 9)
    {
        path: 'ricette/nuova',
        component: FormRicetta,
        title: 'Nuova ricetta',
        canActivate: [loginRichiesto],
    },
    // il dettaglio resta libero: guardare si puo' sempre
    { path: 'ricette/:id', component: DettaglioRicetta, title: 'Ricetta' },
    {
        path: 'ricette/:id/modifica',
        component: FormRicetta,
        title: 'Modifica ricetta',
        canActivate: [loginRichiesto],
    },
    // le pagine qui sotto sono lazy (giorno 6): chi cerca e legge le ricette
    // non le scarica
    {
        path: 'preferiti',
        title: 'I tuoi preferiti',
        canActivate: [loginRichiesto],
        loadComponent: () =>
            import('./pages/pagina-preferiti/pagina-preferiti').then((m) => m.PaginaPreferiti),
    },
    {
        path: 'login',
        title: 'Accedi',
        loadComponent: () => import('./pages/login/login').then((m) => m.Login),
    },
    {
        path: 'registrati',
        title: 'Registrati',
        loadComponent: () =>
            import('./pages/registrazione/registrazione').then((m) => m.Registrazione),
    },
    // la 404 per ultima: se no vince lei su tutte (giorno 6)
    {
        path: '**',
        title: 'Pagina non trovata',
        loadComponent: () => import('./pages/non-trovata/non-trovata').then((m) => m.NonTrovata),
    },
];
