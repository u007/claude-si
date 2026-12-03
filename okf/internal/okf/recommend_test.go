package okf

import (
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"strings"
	"sync"
	"testing"
)

const recommendTestIndex = `---
okf_version: "0.1"
---

# Concepts

- [Deploy pipeline](concepts/deploy.md) - How the deploy pipeline ships a release
- [Billing rounding](concepts/billing.md) - Rounding rules for invoices
- [Old deploy](concepts/old-deploy.md) - Retired deploy steps (deprecated)
`

// jevStub answers every question in a /systemone request. Candidates whose
// instructions contain "Deploy pipeline" are relevant.
type jevStub struct {
	mu     sync.Mutex
	calls  int
	last   judgeRequest
	status int
	choice func(instructions string) string
}

func (s *jevStub) snapshot() (int, judgeRequest) {
	s.mu.Lock()
	defer s.mu.Unlock()
	return s.calls, s.last
}

func startJevStub(t *testing.T, s *jevStub) {
	t.Helper()
	if s.choice == nil {
		s.choice = func(instructions string) string {
			if strings.Contains(instructions, "Deploy pipeline") {
				return "relevant"
			}
			return "not_relevant"
		}
	}
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		var req judgeRequest
		if err := json.NewDecoder(r.Body).Decode(&req); err != nil {
			t.Errorf("stub got a body that is not JSON: %v", err)
		}
		s.mu.Lock()
		s.calls++
		s.last = req
		status, choice := s.status, s.choice
		s.mu.Unlock()
		if status != 0 {
			w.WriteHeader(status)
			return
		}
		answers := map[string]judgeAnswer{}
		for key, q := range req.Questions {
			answers[key] = judgeAnswer{Type: "choice", Choice: choice(q.Instructions)}
		}
		if err := json.NewEncoder(w).Encode(judgeResponse{Answers: answers}); err != nil {
			t.Errorf("stub could not encode: %v", err)
		}
	}))
	t.Cleanup(srv.Close)
	prev := typesafeBaseURL
	typesafeBaseURL = srv.URL
	t.Cleanup(func() { typesafeBaseURL = prev })
	t.Setenv("TYPESAFE_API_KEY", "test-key")
}

func writeTestBundle(t *testing.T, index string) string {
	t.Helper()
	root := t.TempDir()
	writeTestFile(t, filepath.Join(root, "docs", "index.md"), []byte(index))
	return root
}

func writeTestTranscript(t *testing.T, lines ...string) string {
	t.Helper()
	path := filepath.Join(t.TempDir(), "transcript.jsonl")
	if err := os.WriteFile(path, []byte(strings.Join(lines, "\n")+"\n"), 0600); err != nil {
		t.Fatal(err)
	}
	return path
}

func hookInput(t *testing.T, session, transcript, prompt string) io.Reader {
	t.Helper()
	data, err := json.Marshal(recommendInput{SessionID: session, TranscriptPath: transcript, Prompt: prompt})
	if err != nil {
		t.Fatal(err)
	}
	return strings.NewReader(string(data))
}

const userLine = `{"type":"user","message":{"role":"user","content":"how do I deploy a release"}}`

func TestRecommendSilentWithoutBundle(t *testing.T) {
	stub := &jevStub{}
	startJevStub(t, stub)
	root := t.TempDir()
	text, err := Recommend(root, t.TempDir(), hookInput(t, "s1", writeTestTranscript(t, userLine), "deploy"))
	if err != nil || text != "" {
		t.Fatalf("got %q, %v; want silence", text, err)
	}
	if calls, _ := stub.snapshot(); calls != 0 {
		t.Fatalf("judge called %d times without a bundle", calls)
	}
}

func TestRecommendNoticeWithoutKey(t *testing.T) {
	stub := &jevStub{}
	startJevStub(t, stub)
	t.Setenv("TYPESAFE_API_KEY", "")
	root := writeTestBundle(t, recommendTestIndex)
	text, err := Recommend(root, t.TempDir(), hookInput(t, "s1", writeTestTranscript(t, userLine), "deploy"))
	if err != nil {
		t.Fatal(err)
	}
	if !strings.Contains(text, "TYPESAFE_API_KEY is not set") {
		t.Fatalf("missing key notice: %q", text)
	}
	if calls, _ := stub.snapshot(); calls != 0 {
		t.Fatalf("judge called %d times without a key", calls)
	}
}

func TestRecommendOnlyOncePerSession(t *testing.T) {
	stub := &jevStub{}
	startJevStub(t, stub)
	root := writeTestBundle(t, recommendTestIndex)
	state := t.TempDir()
	transcript := writeTestTranscript(t, userLine)

	first, err := Recommend(root, state, hookInput(t, "session-a", transcript, "deploy a release"))
	if err != nil {
		t.Fatal(err)
	}
	if !strings.Contains(first, "- docs/concepts/deploy.md: Deploy pipeline") {
		t.Fatalf("first prompt did not recommend the deploy doc: %q", first)
	}

	second, err := Recommend(root, state, hookInput(t, "session-a", transcript, "deploy again"))
	if err != nil {
		t.Fatal(err)
	}
	if second != "" {
		t.Fatalf("second prompt in the same session repeated a recommendation: %q", second)
	}
	if calls, _ := stub.snapshot(); calls != 1 {
		t.Fatalf("second prompt should not reach the judge, got %d calls", calls)
	}

	other, err := Recommend(root, state, hookInput(t, "session-b", transcript, "deploy a release"))
	if err != nil {
		t.Fatal(err)
	}
	if !strings.Contains(other, "docs/concepts/deploy.md") {
		t.Fatalf("a new session should get the recommendation again: %q", other)
	}
}

func TestRecommendSkipsDeprecatedEntries(t *testing.T) {
	stub := &jevStub{}
	startJevStub(t, stub)
	root := writeTestBundle(t, recommendTestIndex)
	if _, err := Recommend(root, t.TempDir(), hookInput(t, "s1", writeTestTranscript(t, userLine), "deploy steps")); err != nil {
		t.Fatal(err)
	}
	_, last := stub.snapshot()
	for key, q := range last.Questions {
		if strings.Contains(q.Instructions, "Old deploy") {
			t.Fatalf("deprecated entry was sent to the judge as %s", key)
		}
	}
	if len(last.Questions) != 1 {
		t.Fatalf("want 1 candidate, got %d", len(last.Questions))
	}
}

func TestRecommendCapsCandidates(t *testing.T) {
	stub := &jevStub{}
	startJevStub(t, stub)
	var b strings.Builder
	b.WriteString("---\nokf_version: \"0.1\"\n---\n\n# Concepts\n\n")
	for i := range 40 {
		fmt.Fprintf(&b, "- [Deploy note %d](concepts/deploy-%d.md) - deploy step %d\n", i, i, i)
	}
	root := writeTestBundle(t, b.String())
	if _, err := Recommend(root, t.TempDir(), hookInput(t, "s1", writeTestTranscript(t, userLine), "deploy")); err != nil {
		t.Fatal(err)
	}
	_, last := stub.snapshot()
	if len(last.Questions) != recommendCandidateCap {
		t.Fatalf("want %d candidates, got %d", recommendCandidateCap, len(last.Questions))
	}
}

func TestRecommendJudgeFailureIsNoticeAndNotRecorded(t *testing.T) {
	stub := &jevStub{status: http.StatusInternalServerError}
	startJevStub(t, stub)
	root := writeTestBundle(t, recommendTestIndex)
	state := t.TempDir()
	transcript := writeTestTranscript(t, userLine)

	text, err := Recommend(root, state, hookInput(t, "s1", transcript, "deploy"))
	if err != nil {
		t.Fatal(err)
	}
	if !strings.Contains(text, "could not reach its judge") || strings.Contains(text, "- docs/") {
		t.Fatalf("want a judge-failure notice and no recommendation: %q", text)
	}

	stub.mu.Lock()
	stub.status = 0
	stub.mu.Unlock()
	text, err = Recommend(root, state, hookInput(t, "s1", transcript, "deploy"))
	if err != nil {
		t.Fatal(err)
	}
	if !strings.Contains(text, "- docs/concepts/deploy.md") {
		t.Fatalf("a failed check must not suppress the doc later: %q", text)
	}
}

func TestRecommendUnusableAnswerIsReported(t *testing.T) {
	stub := &jevStub{choice: func(string) string { return "maybe" }}
	startJevStub(t, stub)
	root := writeTestBundle(t, recommendTestIndex)
	state := t.TempDir()
	text, err := Recommend(root, state, hookInput(t, "s1", writeTestTranscript(t, userLine), "deploy"))
	if err != nil {
		t.Fatal(err)
	}
	if !strings.Contains(text, "no usable answer for 1 docs") || strings.Contains(text, "- docs/concepts/deploy.md:") {
		t.Fatalf("want an unchecked notice and no recommendation: %q", text)
	}
	if _, err := os.Stat(stateFile(state, "s1")); err == nil {
		t.Fatal("an unchecked doc must not be recorded as recommended")
	}
}

func TestRecommendMissingTranscriptPathIsNotice(t *testing.T) {
	stub := &jevStub{}
	startJevStub(t, stub)
	root := writeTestBundle(t, recommendTestIndex)
	text, err := Recommend(root, t.TempDir(), hookInput(t, "s1", "", "deploy"))
	if err != nil {
		t.Fatal(err)
	}
	if !strings.Contains(text, "no transcript_path") {
		t.Fatalf("missing transcript notice: %q", text)
	}
	if calls, _ := stub.snapshot(); calls != 0 {
		t.Fatalf("judge called %d times without history", calls)
	}
}

func TestRecommendMalformedInputIsError(t *testing.T) {
	root := writeTestBundle(t, recommendTestIndex)
	if _, err := Recommend(root, t.TempDir(), strings.NewReader("not json")); err == nil {
		t.Fatal("expected an error for malformed hook input")
	}
}

func TestRecommendTranscriptExcludesToolResults(t *testing.T) {
	stub := &jevStub{}
	startJevStub(t, stub)
	root := writeTestBundle(t, recommendTestIndex)
	transcript := writeTestTranscript(t,
		`{"type":"user","message":{"role":"user","content":"ship the staging release"}}`,
		`{"type":"assistant","message":{"role":"assistant","content":[{"type":"thinking","thinking":"THINKING_MARKER"},{"type":"text","text":"I will check the pipeline."}]}}`,
		`{"type":"user","message":{"role":"user","content":[{"type":"tool_result","content":"TOOL_OUTPUT_MARKER"}]}}`,
	)
	if _, err := Recommend(root, t.TempDir(), hookInput(t, "s1", transcript, "go")); err != nil {
		t.Fatal(err)
	}
	_, last := stub.snapshot()
	task := last.State["task"]
	for _, want := range []string{"ship the staging release", "I will check the pipeline."} {
		if !strings.Contains(task, want) {
			t.Fatalf("task is missing %q: %q", want, task)
		}
	}
	for _, banned := range []string{"TOOL_OUTPUT_MARKER", "THINKING_MARKER"} {
		if strings.Contains(task, banned) {
			t.Fatalf("task holds %q: %q", banned, task)
		}
	}
}

func TestRecommendHistoryIsTruncated(t *testing.T) {
	stub := &jevStub{}
	startJevStub(t, stub)
	root := writeTestBundle(t, recommendTestIndex)
	old := `{"type":"user","message":{"role":"user","content":"OLD_MARKER ` + strings.Repeat("x", 5000) + `"}}`
	transcript := writeTestTranscript(t, old, `{"type":"assistant","message":{"role":"assistant","content":"recent reply"}}`)
	if _, err := Recommend(root, t.TempDir(), hookInput(t, "s1", transcript, "deploy")); err != nil {
		t.Fatal(err)
	}
	_, last := stub.snapshot()
	if strings.Contains(last.State["task"], "OLD_MARKER") {
		t.Fatal("history kept text older than the excerpt budget")
	}
	if !strings.Contains(last.State["task"], "recent reply") {
		t.Fatal("history dropped the newest message")
	}
}

func TestReadHistoryTailSkipsPartialFirstLineOfWindow(t *testing.T) {
	var lines []string
	filler := `{"type":"progress","data":"` + strings.Repeat("p", 1000) + `"}`
	for range 400 {
		lines = append(lines, filler)
	}
	lines = append(lines, `{"type":"user","message":{"role":"user","content":"latest question"}}`)
	path := writeTestTranscript(t, lines...)
	got, err := readHistoryTail(path, recommendHistoryChars)
	if err != nil {
		t.Fatal(err)
	}
	if got != "user: latest question" {
		t.Fatalf("got %q", got)
	}
}

func TestRecommendTranscriptNotJSONIsNotice(t *testing.T) {
	stub := &jevStub{}
	startJevStub(t, stub)
	root := writeTestBundle(t, recommendTestIndex)
	transcript := writeTestTranscript(t, `{"type":"user"`)
	text, err := Recommend(root, t.TempDir(), hookInput(t, "s1", transcript, "deploy"))
	if err != nil {
		t.Fatal(err)
	}
	if !strings.Contains(text, "could not read the transcript") {
		t.Fatalf("want a transcript notice: %q", text)
	}
	if calls, _ := stub.snapshot(); calls != 0 {
		t.Fatalf("judge called %d times with a broken transcript", calls)
	}
}

func TestRecommendOutputIsOnlyLocalPathAndTitle(t *testing.T) {
	stub := &jevStub{}
	startJevStub(t, stub)
	root := writeTestBundle(t, recommendTestIndex)
	text, err := Recommend(root, t.TempDir(), hookInput(t, "s1", writeTestTranscript(t, userLine), "deploy"))
	if err != nil {
		t.Fatal(err)
	}
	want := "okf recommend: Jev judged these docs in docs/index.md relevant to this prompt. They were not recommended earlier this session. Read the ones that apply before you start.\n- docs/concepts/deploy.md: Deploy pipeline"
	if text != want {
		t.Fatalf("got %q\nwant %q", text, want)
	}
}

func TestReadHistoryTailIgnoresOtherRecordShapes(t *testing.T) {
	path := writeTestTranscript(t,
		`{"type":"attachment","message":"not an object"}`,
		`{"type":"system","message":[1,2,3]}`,
		`{"type":"user","message":{"role":"user","content":"kept question"}}`,
	)
	got, err := readHistoryTail(path, recommendHistoryChars)
	if err != nil {
		t.Fatalf("non-message records must not fail the read: %v", err)
	}
	if got != "user: kept question" {
		t.Fatalf("got %q", got)
	}
}

func TestRecommendPinsJevModel(t *testing.T) {
	stub := &jevStub{}
	startJevStub(t, stub)
	root := writeTestBundle(t, recommendTestIndex)
	if _, err := Recommend(root, t.TempDir(), hookInput(t, "s1", writeTestTranscript(t, userLine), "deploy")); err != nil {
		t.Fatal(err)
	}
	_, last := stub.snapshot()
	if last.Model != "jev-1.14.0" {
		t.Fatalf("model = %q, want pinned jev-1.14.0", last.Model)
	}
}
