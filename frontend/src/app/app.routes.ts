import { Routes } from '@angular/router';
import { loginRichiesto } from './guards/login-richiesto';
import { DettaglioRicetta } from './pages/dettaglio-ricetta/dettaglio-ricetta';
import { FormRicetta } from './pages/form-ricetta/form-ricetta';
import { ListaRicette } from './pages/lista-ricette/lista-ricette';
import { Login } from './pages/login/login';
import { Registrazione } from './pages/registrazione/registrazione';

// La tabella del centralino (giorno 6). Il router la legge dall'alto e si
// ferma alla prima rotta che va bene.
export const routes: Routes = [
    { path: '', redirectTo: 'ricette', pathMatch: 'full' },
    { path: 'ricette', component: ListaRicette, title: 'Ricettario' },
    // 'ricette/nuova' PRIMA di 'ricette/:id': dopo, "nuova" verrebbe preso
    // per un id (giorno 8). canActivate: la guard che chiede il login
    {
        path: 'ricette/nuova',
        component: FormRicetta,
        title: 'Nuova ricetta',
        canActivate: [loginRichiesto],
    },
    { path: 'ricette/:id', component: DettaglioRicetta, title: 'Ricetta' },
    {
        path: 'ricette/:id/modifica',
        component: FormRicetta,
        title: 'Modifica ricetta',
        canActivate: [loginRichiesto],
    },
    { path: 'login', component: Login, title: 'Accedi' },
    { path: 'registrati', component: Registrazione, title: 'Registrati' },
    // la 404 per ultima e lazy: la vede quasi nessuno (giorno 6)
    {
        path: '**',
        title: 'Pagina non trovata',
        loadComponent: () => import('./pages/non-trovata/non-trovata').then((m) => m.NonTrovata),
    },
];
