import { Routes } from '@angular/router';
import { WalletDashboardComponent } from './features/wallet-dashboard/wallet-dashboard.component';
import { AgentChatComponent } from './features/agent-chat/agent-chat.component';

export const routes: Routes = [
  { path: '', pathMatch: 'full', redirectTo: 'wallet' },
  { path: 'wallet', component: WalletDashboardComponent },
  { path: 'agent', component: AgentChatComponent }
];
