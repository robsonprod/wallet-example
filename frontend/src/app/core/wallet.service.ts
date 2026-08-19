import { HttpClient } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { Observable } from 'rxjs';
import { Account, Transaction } from './models';

const BASE_URL = 'http://localhost:8080';

@Injectable({ providedIn: 'root' })
export class WalletService {
  constructor(private http: HttpClient) {}

  listAccounts(): Observable<Account[]> {
    return this.http.get<Account[]>(`${BASE_URL}/accounts`);
  }

  createAccount(ownerName: string): Observable<Account> {
    return this.http.post<Account>(`${BASE_URL}/accounts`, { ownerName });
  }

  getAccount(id: string): Observable<Account> {
    return this.http.get<Account>(`${BASE_URL}/accounts/${id}`);
  }

  listTransactions(accountId: string): Observable<Transaction[]> {
    return this.http.get<Transaction[]>(`${BASE_URL}/accounts/${accountId}/transactions`);
  }

  deposit(accountId: string, amountCents: number): Observable<Account> {
    return this.http.post<Account>(`${BASE_URL}/accounts/${accountId}/deposit`, { amountCents });
  }

  withdraw(accountId: string, amountCents: number): Observable<Account> {
    return this.http.post<Account>(`${BASE_URL}/accounts/${accountId}/withdraw`, { amountCents });
  }

  transfer(accountId: string, toAccountId: string, amountCents: number): Observable<{ from: Account; to: Account }> {
    return this.http.post<{ from: Account; to: Account }>(`${BASE_URL}/accounts/${accountId}/transfer`, {
      toAccountId,
      amountCents
    });
  }
}
