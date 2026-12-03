package okf

import (
	"bytes"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"io/fs"
	"net/http"
	"os"
	"path/filepath"
	"regexp"
	"slices"
	"strings"
	"time"
	"unicode"
)

// Recommend runs on every UserPromptSubmit. It asks TypeSafe Jev which entries of
// docs/index.md match the prompt and the recent chat, and recommends the ones not
// already recommended in this session. Operational failures come back as a notice
// in the returned text, so the prompt is never blocked. Malformed hook input is an error.
func Recommend(projectDir, stateDir string, stdin io.Reader) (string, error) {
	raw, err := io.ReadAll(stdin)
	if err != nil {
		return "", fmt.Errorf("okf recommend: cannot read hook input: %w", err)
	}
	var in recommendInput
	if err := json.Unmarshal(raw, &in); err != nil {
		return "", fmt.Errorf("okf recommend: hook input is not JSON: %w", err)
	}

	indexPath := filepath.Join(projectDir, "docs", "index.md")
	index, err := os.ReadFile(indexPath)
	if errors.Is(err, fs.ErrNotExist) {
		return "", nil
	}
	if err != nil {
		return "", fmt.Errorf("okf recommend: cannot read %s: %w", indexPath, err)
	}
	if !reminderVersionFound(index) {
		return "", nil
	}

	apiKey := os.Getenv("TYPESAFE_API_KEY")
	if apiKey == "" {
		return recommendNotice("TYPESAFE_API_KEY is not set, so docs in docs/index.md were not checked for this prompt."), nil
	}
	if in.SessionID == "" {
		return recommendNotice("hook input has no session_id, so recommendations cannot be tracked; docs were not checked."), nil
	}
	if in.TranscriptPath == "" {
		return recommendNotice("hook input has no transcript_path, so chat history is unavailable; docs were not checked."), nil
	}
	history, err := readHistoryTail(in.TranscriptPath, recommendHistoryChars)
	if err != nil {
		return recommendNotice(fmt.Sprintf("could not read the transcript (%v); docs were not checked.", err)), nil
	}
	recommended, err := loadRecommended(stateDir, in.SessionID)
	if err != nil {
		return recommendNotice(fmt.Sprintf("could not read recommendation state (%v); docs were not checked.", err)), nil
	}

	task := strings.TrimSpace(in.Prompt + "\n\n" + history)
	candidates := rankCandidates(parseIndexEntries(index), recommended, task)
	if len(candidates) == 0 {
		return "", nil
	}

	relevant, unchecked, err := judgeCandidates(apiKey, task, candidates)
	if err != nil {
		return recommendNotice(fmt.Sprintf("could not reach its judge (%v); docs were not checked for this prompt.", err)), nil
	}
	if len(relevant) > recommendMax {
		relevant = relevant[:recommendMax]
	}

	var notices []string
	if len(relevant) > 0 {
		added := make([]string, 0, len(relevant))
		for _, e := range relevant {
			recommended[e.path] = true
			added = append(added, e.path)
		}
		if err := saveRecommended(stateDir, in.SessionID, recommended); err != nil {
			notices = append(notices, fmt.Sprintf("could not save recommendation state (%v); these docs may be recommended again.", err))
		}
	}
	if len(unchecked) > 0 {
		paths := make([]string, 0, len(unchecked))
		for _, e := range unchecked {
			paths = append(paths, "docs/"+e.path)
		}
		notices = append(notices, fmt.Sprintf("Jev gave no usable answer for %d docs, so they were not checked: %s.", len(paths), strings.Join(paths, ", ")))
	}

	var b strings.Builder
	if len(relevant) > 0 {
		b.WriteString("okf recommend: Jev judged these docs in docs/index.md relevant to this prompt. They were not recommended earlier this session. Read the ones that apply before you start.\n")
		for _, e := range relevant {
			fmt.Fprintf(&b, "- docs/%s: %s\n", e.path, e.title)
		}
	}
	for _, n := range notices {
		b.WriteString(recommendNotice(n) + "\n")
	}
	return strings.TrimRight(b.String(), "\n"), nil
}

// shortcut: the history is the last 4000 characters of user and assistant text, upgrade when a prompt needs older context.
const recommendHistoryChars = 4000

// shortcut: the lexical prefilter sends at most 30 entries and drops entries with no term hit, so a relevant doc with no shared word is never judged; upgrade with a larger budget or embeddings when relevant docs are missed.
const recommendCandidateCap = 30

// shortcut: at most 5 docs per prompt, the rest wait for a later prompt, upgrade when a prompt needs more.
const recommendMax = 5

const (
	recommendModel       = "jev-1.14.0" // pinned: ocode catalog lists jev-latest, jev-1.14.0, jev-1.13.0
	recommendTimeout     = 8 * time.Second
	recommendStateDir    = "okf-recommend"
	transcriptWindowSize = 256 << 10
	judgeResponseLimit   = 1 << 20
)

// typesafeBaseURL is a variable so tests can point it at a local stub.
var typesafeBaseURL = "https://api.typesafe.ai/v1"

type recommendInput struct {
	SessionID      string `json:"session_id"`
	TranscriptPath string `json:"transcript_path"`
	Prompt         string `json:"prompt"`
}

type recommendEntry struct {
	title string
	path  string
	desc  string
}

// Matches `- [title](path) - description (deprecated)`, the line shape RenderIndex writes.
var indexLine = regexp.MustCompile(`^- \[(.*?)\]\((.*?)\)(?: - (.*?))?( \(deprecated\))?$`)

func parseIndexEntries(raw []byte) []recommendEntry {
	var entries []recommendEntry
	for line := range strings.SplitSeq(string(raw), "\n") {
		m := indexLine.FindStringSubmatch(strings.TrimRight(line, "\r"))
		if m == nil || m[2] == "" || m[4] != "" {
			continue
		}
		entries = append(entries, recommendEntry{title: m[1], path: m[2], desc: m[3]})
	}
	return entries
}

var recommendStopWords = map[string]bool{
	"the": true, "and": true, "for": true, "with": true, "that": true, "this": true,
	"from": true, "what": true, "how": true, "why": true, "are": true, "was": true,
	"you": true, "can": true, "not": true, "but": true, "have": true, "has": true,
	"into": true, "about": true, "there": true, "then": true, "use": true, "using": true,
}

func termSet(text string) map[string]bool {
	set := map[string]bool{}
	words := strings.FieldsFunc(strings.ToLower(text), func(r rune) bool {
		return !unicode.IsLetter(r) && !unicode.IsDigit(r)
	})
	for _, w := range words {
		if len(w) >= 3 && !recommendStopWords[w] {
			set[w] = true
		}
	}
	return set
}

// rankCandidates scores entries by term hits, title 3 and description 2, the same
// weights the okf skill uses. Entries already recommended in the session are skipped.
func rankCandidates(entries []recommendEntry, recommended map[string]bool, task string) []recommendEntry {
	want := termSet(task)
	type scored struct {
		entry recommendEntry
		score int
	}
	var hits []scored
	for _, e := range entries {
		if recommended[e.path] {
			continue
		}
		titleTerms, descTerms := termSet(e.title), termSet(e.desc)
		score := 0
		for t := range want {
			if titleTerms[t] {
				score += 3
			}
			if descTerms[t] {
				score += 2
			}
		}
		if score > 0 {
			hits = append(hits, scored{e, score})
		}
	}
	slices.SortFunc(hits, func(a, b scored) int {
		if a.score != b.score {
			return b.score - a.score
		}
		return strings.Compare(a.entry.path, b.entry.path)
	})
	out := []recommendEntry{}
	for i := 0; i < len(hits) && i < recommendCandidateCap; i++ {
		out = append(out, hits[i].entry)
	}
	return out
}

type judgeQuestion struct {
	Type         string            `json:"type"`
	Instructions string            `json:"instructions"`
	Criteria     map[string]string `json:"criteria"`
}

type judgeRequest struct {
	State     map[string]string        `json:"state"`
	Model     string                   `json:"model"`
	Questions map[string]judgeQuestion `json:"questions"`
}

type judgeAnswer struct {
	Type   string `json:"type"`
	Choice string `json:"choice"`
}

type judgeResponse struct {
	Answers map[string]judgeAnswer `json:"answers"`
}

// judgeCandidates asks one choice question per candidate in a single Jev request.
// It returns the candidates Jev marked relevant, and those with no usable answer.
func judgeCandidates(apiKey, task string, candidates []recommendEntry) (relevant, unchecked []recommendEntry, err error) {
	questions := make(map[string]judgeQuestion, len(candidates))
	for i, e := range candidates {
		questions[fmt.Sprintf("doc_%d", i)] = judgeQuestion{
			Type: "choice",
			Instructions: fmt.Sprintf(
				"The state holds the user's latest prompt and recent conversation. Decide whether this project document would change how the assistant does that task. Document title: %q. Document summary: %q.",
				e.title, e.desc),
			Criteria: map[string]string{
				"relevant":     "the document holds knowledge the assistant needs to do this task",
				"not_relevant": "the document has no bearing on this task",
			},
		}
	}
	body, err := json.Marshal(judgeRequest{
		State:     map[string]string{"task": task},
		Model:     recommendModel,
		Questions: questions,
	})
	if err != nil {
		return nil, nil, err
	}
	req, err := http.NewRequest(http.MethodPost, typesafeBaseURL+"/systemone", bytes.NewReader(body))
	if err != nil {
		return nil, nil, err
	}
	req.Header.Set("Authorization", "Bearer "+apiKey)
	req.Header.Set("Content-Type", "application/json")
	req.Header.Set("Accept", "application/json")
	client := &http.Client{Timeout: recommendTimeout}
	resp, err := client.Do(req)
	if err != nil {
		return nil, nil, err
	}
	defer resp.Body.Close()
	if resp.StatusCode < 200 || resp.StatusCode > 299 {
		return nil, nil, fmt.Errorf("HTTP %d", resp.StatusCode)
	}
	data, err := io.ReadAll(io.LimitReader(resp.Body, judgeResponseLimit))
	if err != nil {
		return nil, nil, err
	}
	var out judgeResponse
	if err := json.Unmarshal(data, &out); err != nil {
		return nil, nil, fmt.Errorf("judge response is not JSON: %w", err)
	}
	for i, e := range candidates {
		a, ok := out.Answers[fmt.Sprintf("doc_%d", i)]
		switch {
		case ok && a.Type == "choice" && a.Choice == "relevant":
			relevant = append(relevant, e)
		case ok && a.Type == "choice" && a.Choice == "not_relevant":
		default:
			unchecked = append(unchecked, e)
		}
	}
	return relevant, unchecked, nil
}

// transcriptLine keeps message raw: other record types (attachments, snapshots,
// queue entries) carry a message of another shape, and only user and assistant
// records are decoded further.
type transcriptLine struct {
	Type    string          `json:"type"`
	Message json.RawMessage `json:"message"`
}

// readHistoryTail returns the last maxChars of user and assistant text from a
// Claude Code transcript. Tool calls and tool results are left out: they are large,
// and tool output is untrusted text.
func readHistoryTail(path string, maxChars int) (string, error) {
	f, err := os.Open(path)
	if err != nil {
		return "", err
	}
	defer f.Close()
	info, err := f.Stat()
	if err != nil {
		return "", err
	}
	start := max(0, info.Size()-transcriptWindowSize)
	if _, err := f.Seek(start, io.SeekStart); err != nil {
		return "", err
	}
	data, err := io.ReadAll(f)
	if err != nil {
		return "", err
	}
	lines := strings.Split(string(data), "\n")
	if start > 0 {
		lines = lines[1:]
	}
	var texts []string
	total := 0
	for i := len(lines) - 1; i >= 0 && total < maxChars; i-- {
		line := strings.TrimSpace(lines[i])
		if line == "" {
			continue
		}
		var tl transcriptLine
		if err := json.Unmarshal([]byte(line), &tl); err != nil {
			return "", fmt.Errorf("transcript line is not JSON: %w", err)
		}
		if tl.Type != "user" && tl.Type != "assistant" {
			continue
		}
		var msg struct {
			Content json.RawMessage `json:"content"`
		}
		if err := json.Unmarshal(tl.Message, &msg); err != nil {
			return "", fmt.Errorf("transcript %s message is not an object: %w", tl.Type, err)
		}
		text, err := messageText(msg.Content)
		if err != nil {
			return "", err
		}
		if text == "" {
			continue
		}
		texts = append(texts, tl.Type+": "+text)
		total += len(text)
	}
	slices.Reverse(texts)
	runes := []rune(strings.Join(texts, "\n"))
	if len(runes) > maxChars {
		runes = runes[len(runes)-maxChars:]
	}
	return string(runes), nil
}

// messageText reads a message's content: a plain string, or a list of blocks of
// which only `text` blocks are kept.
func messageText(raw json.RawMessage) (string, error) {
	if len(raw) == 0 {
		return "", nil
	}
	var s string
	if err := json.Unmarshal(raw, &s); err == nil {
		return s, nil
	}
	var blocks []struct {
		Type string `json:"type"`
		Text string `json:"text"`
	}
	if err := json.Unmarshal(raw, &blocks); err != nil {
		return "", fmt.Errorf("unexpected message content in transcript: %w", err)
	}
	var parts []string
	for _, b := range blocks {
		if b.Type == "text" && b.Text != "" {
			parts = append(parts, b.Text)
		}
	}
	return strings.Join(parts, "\n"), nil
}

var unsafeSessionChars = regexp.MustCompile(`[^A-Za-z0-9_-]`)

func stateFile(stateDir, sessionID string) string {
	return filepath.Join(stateDir, unsafeSessionChars.ReplaceAllString(sessionID, "_")+".json")
}

func loadRecommended(stateDir, sessionID string) (map[string]bool, error) {
	set := map[string]bool{}
	raw, err := os.ReadFile(stateFile(stateDir, sessionID))
	if errors.Is(err, fs.ErrNotExist) {
		return set, nil
	}
	if err != nil {
		return nil, err
	}
	var paths []string
	if err := json.Unmarshal(raw, &paths); err != nil {
		return nil, fmt.Errorf("state file is not valid JSON: %w", err)
	}
	for _, p := range paths {
		set[p] = true
	}
	return set, nil
}

// saveRecommended writes the full set through a temp file and a rename, so a
// failed write never leaves a half-written state file.
func saveRecommended(stateDir, sessionID string, recommended map[string]bool) error {
	if err := os.MkdirAll(stateDir, 0700); err != nil {
		return err
	}
	paths := make([]string, 0, len(recommended))
	for p := range recommended {
		paths = append(paths, p)
	}
	slices.Sort(paths)
	data, err := json.Marshal(paths)
	if err != nil {
		return err
	}
	tmp, err := os.CreateTemp(stateDir, "recommended-*.tmp")
	if err != nil {
		return err
	}
	if _, err := tmp.Write(data); err != nil {
		tmp.Close()
		os.Remove(tmp.Name())
		return err
	}
	if err := tmp.Close(); err != nil {
		os.Remove(tmp.Name())
		return err
	}
	return os.Rename(tmp.Name(), stateFile(stateDir, sessionID))
}

func recommendNotice(text string) string {
	return "okf recommend: " + text
}
