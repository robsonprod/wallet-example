import { HttpClient } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { Observable, Subject } from 'rxjs';
import { AgentEvent, ToolDescription } from './models';

const HTTP_BASE_URL = 'http://localhost:8000';
const WS_URL = 'ws://localhost:8000/ws/chat';

/**
 * Fala com o agent-api (FastAPI) via WebSocket. Cada evento emitido corresponde
 * a um passo do raciocinio do agente: texto, decisao de chamar uma tool, ou
 * resultado da tool - deixando o "pensamento" visivel no frontend.
 */
@Injectable({ providedIn: 'root' })
export class AgentService {
  private socket?: WebSocket;
  private events$ = new Subject<AgentEvent>();
  private connected = false;

  constructor(private http: HttpClient) {}

  listTools(): Observable<ToolDescription[]> {
    return this.http.get<ToolDescription[]>(`${HTTP_BASE_URL}/tools`);
  }

  connect(): Observable<AgentEvent> {
    if (!this.connected) {
      this.socket = new WebSocket(WS_URL);
      this.socket.onmessage = (msg) => this.events$.next(JSON.parse(msg.data) as AgentEvent);
      this.socket.onerror = () => this.events$.error(new Error('Erro na conexao com o agent-api'));
      this.connected = true;
    }
    return this.events$.asObservable();
  }

  sendMessage(message: string): void {
    this.socket?.send(JSON.stringify({ message }));
  }

  disconnect(): void {
    this.socket?.close();
    this.connected = false;
  }
}
