package com.estudoid.wallet

import kotlinx.serialization.Serializable

@Serializable
data class Account(
    val id: String,
    val ownerName: String,
    val balanceCents: Long
)

@Serializable
enum class TransactionType { DEPOSIT, WITHDRAW, TRANSFER_OUT, TRANSFER_IN }

@Serializable
data class Transaction(
    val id: String,
    val accountId: String,
    val type: TransactionType,
    val amountCents: Long,
    val counterpartyAccountId: String? = null,
    val timestamp: Long
)

@Serializable
data class CreateAccountRequest(val ownerName: String)

@Serializable
data class AmountRequest(val amountCents: Long)

@Serializable
data class TransferRequest(val toAccountId: String, val amountCents: Long)

@Serializable
data class ErrorResponse(val error: String)
