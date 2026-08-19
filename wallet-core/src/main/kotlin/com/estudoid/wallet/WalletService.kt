package com.estudoid.wallet

import java.util.UUID
import java.util.concurrent.ConcurrentHashMap

class AccountNotFoundException(id: String) : RuntimeException("Account not found: $id")
class InsufficientFundsException(id: String) : RuntimeException("Insufficient funds in account: $id")
class InvalidAmountException(msg: String) : RuntimeException(msg)

class WalletService {
    private val accounts = ConcurrentHashMap<String, Account>()
    private val transactions = ConcurrentHashMap<String, MutableList<Transaction>>()
    private val lock = Any()

    fun createAccount(ownerName: String): Account {
        val account = Account(id = UUID.randomUUID().toString(), ownerName = ownerName, balanceCents = 0)
        accounts[account.id] = account
        transactions[account.id] = mutableListOf()
        return account
    }

    fun listAccounts(): List<Account> = accounts.values.sortedBy { it.ownerName }

    fun getAccount(id: String): Account = accounts[id] ?: throw AccountNotFoundException(id)

    fun listTransactions(accountId: String): List<Transaction> {
        getAccount(accountId)
        return transactions[accountId]?.sortedByDescending { it.timestamp } ?: emptyList()
    }

    fun deposit(accountId: String, amountCents: Long): Account = synchronized(lock) {
        requirePositive(amountCents)
        val account = getAccount(accountId)
        val updated = account.copy(balanceCents = account.balanceCents + amountCents)
        accounts[accountId] = updated
        recordTransaction(accountId, TransactionType.DEPOSIT, amountCents)
        updated
    }

    fun withdraw(accountId: String, amountCents: Long): Account = synchronized(lock) {
        requirePositive(amountCents)
        val account = getAccount(accountId)
        if (account.balanceCents < amountCents) throw InsufficientFundsException(accountId)
        val updated = account.copy(balanceCents = account.balanceCents - amountCents)
        accounts[accountId] = updated
        recordTransaction(accountId, TransactionType.WITHDRAW, amountCents)
        updated
    }

    fun transfer(fromAccountId: String, toAccountId: String, amountCents: Long): Pair<Account, Account> =
        synchronized(lock) {
            requirePositive(amountCents)
            val from = getAccount(fromAccountId)
            val to = getAccount(toAccountId)
            if (from.balanceCents < amountCents) throw InsufficientFundsException(fromAccountId)
            val updatedFrom = from.copy(balanceCents = from.balanceCents - amountCents)
            val updatedTo = to.copy(balanceCents = to.balanceCents + amountCents)
            accounts[fromAccountId] = updatedFrom
            accounts[toAccountId] = updatedTo
            recordTransaction(fromAccountId, TransactionType.TRANSFER_OUT, amountCents, toAccountId)
            recordTransaction(toAccountId, TransactionType.TRANSFER_IN, amountCents, fromAccountId)
            updatedFrom to updatedTo
        }

    private fun requirePositive(amountCents: Long) {
        if (amountCents <= 0) throw InvalidAmountException("amountCents must be positive")
    }

    private fun recordTransaction(
        accountId: String,
        type: TransactionType,
        amountCents: Long,
        counterpartyAccountId: String? = null
    ) {
        val tx = Transaction(
            id = UUID.randomUUID().toString(),
            accountId = accountId,
            type = type,
            amountCents = amountCents,
            counterpartyAccountId = counterpartyAccountId,
            timestamp = System.currentTimeMillis()
        )
        transactions.getOrPut(accountId) { mutableListOf() }.add(tx)
    }
}
