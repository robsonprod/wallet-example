import { CommonModule } from '@angular/common';
import { Component, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { WalletService } from '../../core/wallet.service';
import { Account, Transaction } from '../../core/models';

@Component({
  selector: 'app-wallet-dashboard',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './wallet-dashboard.component.html',
  styleUrl: './wallet-dashboard.component.css'
})
export class WalletDashboardComponent implements OnInit {
  accounts = signal<Account[]>([]);
  selectedAccount = signal<Account | null>(null);
  transactions = signal<Transaction[]>([]);
  errorMessage = signal<string | null>(null);

  newAccountOwnerName = '';
  amountInReais = 0;
  transferToAccountId = '';

  constructor(private wallet: WalletService) {}

  ngOnInit(): void {
    this.reloadAccounts();
  }

  reloadAccounts(): void {
    this.wallet.listAccounts().subscribe({
      next: (accounts) => this.accounts.set(accounts),
      error: () => this.errorMessage.set('Nao foi possivel conectar na wallet-core (http://localhost:8080). Ela esta rodando?')
    });
  }

  createAccount(): void {
    if (!this.newAccountOwnerName.trim()) return;
    this.wallet.createAccount(this.newAccountOwnerName.trim()).subscribe({
      next: () => {
        this.newAccountOwnerName = '';
        this.reloadAccounts();
      },
      error: (err) => this.errorMessage.set(err.message)
    });
  }

  selectAccount(account: Account): void {
    this.selectedAccount.set(account);
    this.loadTransactions(account.id);
  }

  private loadTransactions(accountId: string): void {
    this.wallet.listTransactions(accountId).subscribe((txs) => this.transactions.set(txs));
  }

  private refreshSelected(): void {
    const current = this.selectedAccount();
    if (!current) return;
    this.wallet.getAccount(current.id).subscribe((account) => {
      this.selectedAccount.set(account);
      this.loadTransactions(account.id);
      this.reloadAccounts();
    });
  }

  private amountCents(): number {
    return Math.round(this.amountInReais * 100);
  }

  deposit(): void {
    const account = this.selectedAccount();
    if (!account || this.amountCents() <= 0) return;
    this.wallet.deposit(account.id, this.amountCents()).subscribe({
      next: () => {
        this.amountInReais = 0;
        this.refreshSelected();
      },
      error: (err) => this.errorMessage.set(err.error?.error ?? err.message)
    });
  }

  withdraw(): void {
    const account = this.selectedAccount();
    if (!account || this.amountCents() <= 0) return;
    this.wallet.withdraw(account.id, this.amountCents()).subscribe({
      next: () => {
        this.amountInReais = 0;
        this.refreshSelected();
      },
      error: (err) => this.errorMessage.set(err.error?.error ?? err.message)
    });
  }

  transfer(): void {
    const account = this.selectedAccount();
    if (!account || this.amountCents() <= 0 || !this.transferToAccountId.trim()) return;
    this.wallet.transfer(account.id, this.transferToAccountId.trim(), this.amountCents()).subscribe({
      next: () => {
        this.amountInReais = 0;
        this.transferToAccountId = '';
        this.refreshSelected();
      },
      error: (err) => this.errorMessage.set(err.error?.error ?? err.message)
    });
  }

  formatCents(cents: number): string {
    return (cents / 100).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' });
  }
}
