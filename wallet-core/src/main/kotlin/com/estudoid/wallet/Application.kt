package com.estudoid.wallet

import io.ktor.http.HttpStatusCode
import io.ktor.serialization.kotlinx.json.json
import io.ktor.server.application.Application
import io.ktor.server.application.call
import io.ktor.server.application.install
import io.ktor.server.engine.embeddedServer
import io.ktor.server.netty.Netty
import io.ktor.server.plugins.callloging.CallLogging
import io.ktor.server.plugins.contentnegotiation.ContentNegotiation
import io.ktor.server.plugins.cors.routing.CORS
import io.ktor.server.plugins.statuspages.StatusPages
import io.ktor.http.HttpHeaders
import io.ktor.http.HttpMethod
import io.ktor.server.request.receive
import io.ktor.server.response.respond
import io.ktor.server.routing.get
import io.ktor.server.routing.post
import io.ktor.server.routing.route
import io.ktor.server.routing.routing
import kotlinx.serialization.json.Json

fun main() {
    embeddedServer(Netty, port = 8080, host = "0.0.0.0", module = Application::walletModule).start(wait = true)
}

fun Application.walletModule() {
    val service = WalletService()

    install(ContentNegotiation) {
        json(Json { prettyPrint = true; ignoreUnknownKeys = true })
    }
    install(CallLogging)
    install(CORS) {
        allowMethod(HttpMethod.Options)
        allowMethod(HttpMethod.Get)
        allowMethod(HttpMethod.Post)
        allowHeader(HttpHeaders.ContentType)
        allowHost("localhost:4200")
    }
    install(StatusPages) {
        exception<AccountNotFoundException> { call, cause ->
            call.respond(HttpStatusCode.NotFound, ErrorResponse(cause.message ?: "not found"))
        }
        exception<InsufficientFundsException> { call, cause ->
            call.respond(HttpStatusCode.UnprocessableEntity, ErrorResponse(cause.message ?: "insufficient funds"))
        }
        exception<InvalidAmountException> { call, cause ->
            call.respond(HttpStatusCode.BadRequest, ErrorResponse(cause.message ?: "invalid amount"))
        }
    }

    routing {
        route("/accounts") {
            get {
                call.respond(service.listAccounts())
            }
            post {
                val req = call.receive<CreateAccountRequest>()
                call.respond(HttpStatusCode.Created, service.createAccount(req.ownerName))
            }
            route("/{id}") {
                get {
                    val id = call.parameters["id"]!!
                    call.respond(service.getAccount(id))
                }
                get("/transactions") {
                    val id = call.parameters["id"]!!
                    call.respond(service.listTransactions(id))
                }
                post("/deposit") {
                    val id = call.parameters["id"]!!
                    val req = call.receive<AmountRequest>()
                    call.respond(service.deposit(id, req.amountCents))
                }
                post("/withdraw") {
                    val id = call.parameters["id"]!!
                    val req = call.receive<AmountRequest>()
                    call.respond(service.withdraw(id, req.amountCents))
                }
                post("/transfer") {
                    val id = call.parameters["id"]!!
                    val req = call.receive<TransferRequest>()
                    val (from, to) = service.transfer(id, req.toAccountId, req.amountCents)
                    call.respond(mapOf("from" to from, "to" to to))
                }
            }
        }
    }
}
