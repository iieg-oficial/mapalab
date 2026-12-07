import Markdown from 'react-markdown';
import remarkGfm from 'remark-gfm';

const PLUGINS = [remarkGfm];

const COMPONENTES = {
    p: ({ children }) => <p className="wrap-break-word">{children}</p>,
    ul: ({ children }) => <ul className="list-disc pl-4 flex flex-col gap-0.5">{children}</ul>,
    ol: ({ children }) => <ol className="list-decimal pl-4 flex flex-col gap-0.5">{children}</ol>,
    li: ({ children }) => <li className="pl-0.5">{children}</li>,
    strong: ({ children }) => <strong className="font-semibold">{children}</strong>,
    a: ({ href, children }) => <a href={href} target="_blank" rel="noopener noreferrer" className="text-[#703088] underline">{children}</a>,
    table: ({ children }) => (
        <div className="max-w-full overflow-x-auto">
            <table className="w-full border-collapse text-[11px]/[16px]">{children}</table>
        </div>
    ),
    th: ({ children }) => <th className="border border-[#191919]/15 px-2 py-1 text-left font-semibold">{children}</th>,
    td: ({ children }) => <td className="border border-[#191919]/15 px-2 py-1 align-top">{children}</td>,
};

const AsistenteMarkdown = ({ texto }) => (
    <div className="flex flex-col gap-2">
        <Markdown remarkPlugins={PLUGINS} components={COMPONENTES}>{texto}</Markdown>
    </div>
);

export default AsistenteMarkdown;
