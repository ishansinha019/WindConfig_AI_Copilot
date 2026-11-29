import { useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { BookOpen, Bot, Info, Sparkles } from "lucide-react";

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import {
  askAiChat,
  type CitationItem,
  getAiReadiness,
  getAiStatus,
  getAiSummary,
} from "@/lib/api";

type AiAssistantPanelProps = {
  contractId: string;
  configId?: string;
  latestVersionId?: string;
};

export function AiAssistantPanel({
  contractId,
  configId,
  latestVersionId,
}: AiAssistantPanelProps) {
  const hasSavedVersion = Boolean(configId && latestVersionId);
  const [question, setQuestion] = useState("");
  const [answerText, setAnswerText] = useState<string | null>(null);
  const [citations, setCitations] = useState<CitationItem[]>([]);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const statusQuery = useQuery({
    queryKey: ["ai-status"],
    queryFn: getAiStatus,
    staleTime: 60_000,
    retry: false,
  });

  const summaryMutation = useMutation({
    mutationFn: () => getAiSummary(contractId, configId ?? "", latestVersionId ?? ""),
    onSuccess: (res) => {
      setErrorMsg(null);
      setAnswerText(res.summary);
      setCitations(res.citations);
    },
    onError: (err: Error) => {
      setErrorMsg(err.message);
    },
  });

  const readinessMutation = useMutation({
    mutationFn: () => getAiReadiness(contractId, configId ?? "", latestVersionId ?? ""),
    onSuccess: (res) => {
      setErrorMsg(null);
      setAnswerText(res.explanation);
      setCitations(res.citations);
    },
    onError: (err: Error) => {
      setErrorMsg(err.message);
    },
  });

  const chatMutation = useMutation({
    mutationFn: (q: string) => askAiChat(q, contractId),
    onSuccess: (res) => {
      setErrorMsg(null);
      setAnswerText(res.answer);
      setCitations(res.citations);
    },
    onError: (err: Error) => {
      setErrorMsg(err.message);
    },
  });

  const isBusy =
    summaryMutation.isPending || readinessMutation.isPending || chatMutation.isPending;
  const aiAvailable = statusQuery.data?.available ?? false;

  const handleAsk = (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = question.trim();
    if (!trimmed) return;
    chatMutation.mutate(trimmed);
  };

  return (
    <Card>
      <CardHeader className="flex flex-row flex-wrap items-center justify-between gap-3 pb-3">
        <div className="flex items-center gap-2">
          <Bot className="h-5 w-5 text-primary" aria-hidden="true" />
          <div>
            <CardTitle className="text-base">AI & RAG Copilot</CardTitle>
            <p className="text-xs text-muted-foreground">
              Explains readiness errors, summarizes configs, and answers domain questions from{" "}
              <code className="text-[11px]">docs/knowledge</code>.
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          {statusQuery.data && (
            <Badge
              variant="outline"
              className={
                aiAvailable
                  ? "border-emerald-200 bg-emerald-50 text-emerald-800"
                  : "border-slate-200 bg-slate-100 text-slate-700"
              }
            >
              {aiAvailable
                ? `Gemini Online (${statusQuery.data.model})`
                : `AI Unconfigured · ${statusQuery.data.knowledge_chunks} KB chunks indexed`}
            </Badge>
          )}
        </div>
      </CardHeader>

      <CardContent className="space-y-4">
        {statusQuery.data && !aiAvailable && (
          <Alert className="border-slate-200 bg-slate-50 text-slate-800">
            <Info className="h-4 w-4 text-slate-600" />
            <AlertTitle className="text-xs font-semibold">
              Gemini API key is not configured
            </AlertTitle>
            <AlertDescription className="text-xs text-muted-foreground">
              Core contract configuration, deterministic readiness validation, and publishing still
              work normally. Set <code className="text-[11px]">GEMINI_API_KEY</code> on the backend
              to enable AI explanations.
            </AlertDescription>
          </Alert>
        )}

        <Tabs defaultValue={hasSavedVersion ? "readiness" : "chat"}>
          <TabsList>
            {hasSavedVersion && (
              <>
                <TabsTrigger value="readiness">Explain Readiness</TabsTrigger>
                <TabsTrigger value="summary">Summarize Config</TabsTrigger>
              </>
            )}
            <TabsTrigger value="chat">Ask Knowledge Base</TabsTrigger>
          </TabsList>

          {hasSavedVersion && (
            <>
              <TabsContent value="readiness" className="space-y-3 pt-2">
                <p className="text-xs text-muted-foreground">
                  Get a plain-English explanation of blocking readiness errors and next actions.
                </p>
                <Button
                  type="button"
                  size="sm"
                  disabled={!aiAvailable || isBusy}
                  onClick={() => readinessMutation.mutate()}
                >
                  <Sparkles className="mr-1.5 h-3.5 w-3.5" />
                  {readinessMutation.isPending ? "Analyzing..." : "Explain readiness"}
                </Button>
              </TabsContent>

              <TabsContent value="summary" className="space-y-3 pt-2">
                <p className="text-xs text-muted-foreground">
                  Generate a manager-ready summary of this saved configuration version.
                </p>
                <Button
                  type="button"
                  size="sm"
                  disabled={!aiAvailable || isBusy}
                  onClick={() => summaryMutation.mutate()}
                >
                  <Sparkles className="mr-1.5 h-3.5 w-3.5" />
                  {summaryMutation.isPending ? "Summarizing..." : "Summarize configuration"}
                </Button>
              </TabsContent>
            </>
          )}

          <TabsContent value="chat" className="space-y-3 pt-2">
            <form onSubmit={handleAsk} className="flex gap-2">
              <Input
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                placeholder="e.g. How does the overlap rule work for TBA configs?"
                className="text-xs"
              />
              <Button type="submit" size="sm" disabled={!aiAvailable || isBusy || !question.trim()}>
                {chatMutation.isPending ? "Asking..." : "Ask"}
              </Button>
            </form>
          </TabsContent>
        </Tabs>

        {errorMsg && (
          <Alert variant="destructive">
            <AlertDescription className="text-xs">{errorMsg}</AlertDescription>
          </Alert>
        )}

        {answerText && (
          <div className="space-y-3 rounded-md border border-border bg-muted/30 p-4 text-xs leading-relaxed text-foreground">
            <div className="whitespace-pre-wrap">{answerText}</div>
            {citations.length > 0 && (
              <div className="border-t border-border pt-2.5">
                <div className="mb-1.5 flex items-center gap-1.5 font-semibold text-muted-foreground">
                  <BookOpen className="h-3.5 w-3.5" />
                  Retrieved Knowledge Sources
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {citations.map((cit, idx) => (
                    <Badge key={`${cit.source}-${idx}`} variant="secondary" className="text-[11px]">
                      {cit.source} · {cit.heading}
                    </Badge>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
      </CardContent>
    </Card>
  );
}
