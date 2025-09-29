import React, { useState, useEffect, useRef } from "react";
import "./App.css";
import { Button } from "./components/ui/button";
import { Input } from "./components/ui/input";
import { Card, CardContent, CardHeader } from "./components/ui/card";
import { ScrollArea } from "./components/ui/scroll-area";
import { Separator } from "./components/ui/separator";
import { toast } from "sonner";
import { Toaster } from "./components/ui/sonner";
import axios from "axios";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

function App() {
  const [messages, setMessages] = useState([]);
  const [currentMessage, setCurrentMessage] = useState("");
  const [sessionId, setSessionId] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const messagesEndRef = useRef(null);

  // Auto-scroll para a última mensagem
  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  // Iniciar nova sessão de chat
  const startNewSession = async () => {
    try {
      const response = await axios.post(`${API}/chat/start`);
      setSessionId(response.data.session_id);
      setMessages([]);
      toast.success("Nova conversa iniciada!");
    } catch (error) {
      console.error("Erro ao iniciar sessão:", error);
      toast.error("Erro ao iniciar nova conversa");
    }
  };

  // Enviar mensagem
  const sendMessage = async () => {
    if (!currentMessage.trim()) return;
    if (!sessionId) {
      await startNewSession();
      return;
    }

    const messageText = currentMessage.trim();
    setCurrentMessage("");
    setIsLoading(true);

    // Adicionar mensagem do usuário imediatamente
    const userMessage = {
      id: Date.now(),
      message: messageText,
      is_user: true,
      timestamp: new Date().toISOString()
    };
    setMessages(prev => [...prev, userMessage]);

    try {
      const response = await axios.post(`${API}/chat/message`, {
        session_id: sessionId,
        message: messageText
      });

      // Adicionar resposta do IA
      const aiMessage = {
        id: Date.now() + 1,
        message: response.data.message,
        is_user: false,
        timestamp: new Date().toISOString()
      };
      setMessages(prev => [...prev, aiMessage]);
    } catch (error) {
      console.error("Erro ao enviar mensagem:", error);
      toast.error("Erro ao enviar mensagem");
    } finally {
      setIsLoading(false);
    }
  };

  // Iniciar sessão automaticamente ao carregar
  useEffect(() => {
    startNewSession();
  }, []);

  // Lidar com Enter para enviar
  const handleKeyPress = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 via-white to-emerald-50">
      <Toaster />
      
      {/* Header */}
      <div className="bg-white/80 backdrop-blur-sm border-b border-gray-200 sticky top-0 z-10">
        <div className="max-w-4xl mx-auto px-4 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <div className="w-10 h-10 bg-gradient-to-r from-blue-500 to-emerald-500 rounded-full flex items-center justify-center">
                <span className="text-white font-bold text-lg">🤖</span>
              </div>
              <div>
                <h1 className="text-2xl font-bold text-gray-800">Assistente de Suporte</h1>
                <p className="text-sm text-gray-600">Estou aqui para ajudar você!</p>
              </div>
            </div>
            <Button 
              onClick={startNewSession}
              variant="outline"
              className="hover:bg-blue-50"
              data-testid="new-chat-btn"
            >
              Nova Conversa
            </Button>
          </div>
        </div>
      </div>

      {/* Chat Container */}
      <div className="max-w-4xl mx-auto px-4 py-6">
        <Card className="h-[calc(100vh-180px)] flex flex-col shadow-xl border-0 bg-white/90 backdrop-blur-sm">
          {/* Messages Area */}
          <CardContent className="flex-1 p-0 overflow-hidden">
            <ScrollArea className="h-full px-6 py-4">
              {messages.length === 0 && (
                <div className="flex flex-col items-center justify-center h-full text-center">
                  <div className="w-20 h-20 bg-gradient-to-r from-blue-100 to-emerald-100 rounded-full flex items-center justify-center mb-4">
                    <span className="text-3xl">💬</span>
                  </div>
                  <h3 className="text-xl font-semibold text-gray-700 mb-2">Olá! Como posso ajudar você hoje?</h3>
                  <p className="text-gray-500 max-w-md">
                    Sou seu assistente de suporte ao cliente. Pode me fazer qualquer pergunta!
                  </p>
                </div>
              )}
              
              <div className="space-y-4">
                {messages.map((msg) => (
                  <div
                    key={msg.id}
                    className={`flex ${msg.is_user ? "justify-end" : "justify-start"}`}
                    data-testid={msg.is_user ? "user-message" : "ai-message"}
                  >
                    <div
                      className={`max-w-[80%] rounded-2xl px-4 py-3 ${
                        msg.is_user
                          ? "bg-gradient-to-r from-blue-500 to-blue-600 text-white ml-auto"
                          : "bg-gray-100 text-gray-800 mr-auto"
                      }`}
                    >
                      <p className="whitespace-pre-wrap">{msg.message}</p>
                      <p className={`text-xs mt-2 ${
                        msg.is_user ? "text-blue-100" : "text-gray-500"
                      }`}>
                        {new Date(msg.timestamp).toLocaleTimeString()}
                      </p>
                    </div>
                  </div>
                ))}
                
                {isLoading && (
                  <div className="flex justify-start" data-testid="typing-indicator">
                    <div className="bg-gray-100 rounded-2xl px-4 py-3 mr-auto">
                      <div className="flex space-x-1">
                        <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce"></div>
                        <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{animationDelay: '0.1s'}}></div>
                        <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{animationDelay: '0.2s'}}></div>
                      </div>
                    </div>
                  </div>
                )}
              </div>
              <div ref={messagesEndRef} />
            </ScrollArea>
          </CardContent>
          
          <Separator />
          
          {/* Input Area */}
          <div className="p-6">
            <div className="flex space-x-3">
              <Input
                value={currentMessage}
                onChange={(e) => setCurrentMessage(e.target.value)}
                onKeyPress={handleKeyPress}
                placeholder="Digite sua mensagem..."
                className="flex-1 rounded-full border-gray-200 focus:border-blue-400 focus:ring-blue-400"
                disabled={isLoading}
                data-testid="message-input"
              />
              <Button
                onClick={sendMessage}
                disabled={!currentMessage.trim() || isLoading}
                className="rounded-full px-6 bg-gradient-to-r from-blue-500 to-emerald-500 hover:from-blue-600 hover:to-emerald-600 text-white font-medium"
                data-testid="send-message-btn"
              >
                {isLoading ? (
                  <div className="w-5 h-5 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
                ) : (
                  <span>Enviar</span>
                )}
              </Button>
            </div>
          </div>
        </Card>
      </div>
    </div>
  );
}

export default App;
