import { CommonModule } from '@angular/common';
import { Component, OnDestroy, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { AgentService } from '../../core/agent.service';
import { AgentEvent, ToolDescription } from '../../core/models';

interface ChatLine {
  kind: 'user' | 'agent-text' | 'tool-call' | 'tool-result';
  text: string;
}

@Component({
  selector: 'app-agent-chat',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './agent-chat.component.html',
  styleUrl: './agent-chat.component.css'
})
export class AgentChatComponent implements OnInit, OnDestroy {
  tools = signal<ToolDescription[]>([]);
  lines = signal<ChatLine[]>([]);
  connectionError = signal<string | null>(null);
  message = '';

  constructor(private agent: AgentService) {}

  ngOnInit(): void {
    this.agent.listTools().subscribe({
      next: (tools) => this.tools.set(tools),
      error: () => this.connectionError.set('Nao foi possivel conectar no agent-api (http://localhost:8000). Ele esta rodando?')
    });

    this.agent.connect().subscribe({
      next: (event) => this.handleEvent(event),
      error: () => this.connectionError.set('Conexao WebSocket com o agent-api falhou.')
    });
  }

  ngOnDestroy(): void {
    this.agent.disconnect();
  }

  private handleEvent(event: AgentEvent): void {
    if (event.type === 'text') {
      this.push('agent-text', event.content);
    } else if (event.type === 'tool_call') {
      this.push('tool-call', `chamando ${event.name}(${JSON.stringify(event.args)})`);
    } else if (event.type === 'tool_result') {
      this.push('tool-result', `${event.name} -> ${event.result}`);
    }
  }

  private push(kind: ChatLine['kind'], text: string): void {
    this.lines.update((lines) => [...lines, { kind, text }]);
  }

  send(): void {
    const text = this.message.trim();
    if (!text) return;
    this.push('user', text);
    this.agent.sendMessage(text);
    this.message = '';
  }
}
