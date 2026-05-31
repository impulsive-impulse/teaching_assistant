import { Badge, Card, ProgressBar, Text, Toolbar, ToolbarButton } from "@fluentui/react-components";
import { ArrowUploadRegular, BookOpenRegular } from "@fluentui/react-icons";
import { BookSummary, JobSummary } from "../api";

type BookSidebarProps = {
  books: BookSummary[];
  activeBookId: string;
  job: JobSummary | null;
  onSelectBook: (bookId: string) => void;
  onUpload: (file: File | undefined) => void;
};

/**
 * Left workbench pane.
 *
 * It handles book selection and PDF upload affordances only; upload side effects
 * stay in `useBooks`, which keeps this component presentational.
 */
export function BookSidebar({ books, activeBookId, job, onSelectBook, onUpload }: BookSidebarProps) {
  return (
    <aside className="leftPane">
      <Toolbar className="topToolbar">
        <ToolbarButton icon={<BookOpenRegular />} appearance="subtle">
          Books
        </ToolbarButton>
      </Toolbar>

      <label className="uploadTarget">
        <ArrowUploadRegular />
        <span>Upload PDF</span>
        <input type="file" accept="application/pdf" onChange={(event) => onUpload(event.target.files?.[0])} />
      </label>

      {job && job.state !== "ready" && (
        <Card className="jobCard">
          <Text weight="semibold">{job.message}</Text>
          <ProgressBar value={job.progress} />
          {job.error && <Text className="errorText">{job.error}</Text>}
        </Card>
      )}

      <div className="bookList">
        {books.map((book) => (
          <button
            className={book.id === activeBookId ? "bookItem active" : "bookItem"}
            key={book.id}
            onClick={() => onSelectBook(book.id)}
          >
            <span>{book.title}</span>
            <Badge appearance={book.status === "ready" ? "filled" : "outline"}>{book.status}</Badge>
          </button>
        ))}
      </div>
    </aside>
  );
}

