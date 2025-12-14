import { useState, useEffect } from 'react';
import { FileText, Plus, Trash2, Download, Shuffle } from 'lucide-react';
import { useThemeGlobal } from '@/components/common/theme/ThemeProvider';
import Card from '@/components/common/ui/cards/Card';
import api from '@/services/api';
import { toast } from 'react-toastify';

export default function PaperGenerator() {
  const { theme } = useThemeGlobal();
  const darkMode = theme === 'dark';

  const [paperConfig, setPaperConfig] = useState({
    subject: 'Mathematics',
    courseId: null,
    difficulty: 'medium',
    duration: '60',
    totalMarks: 100,
    sections: [
      {
        id: 1,
        name: 'Multiple Choice',
        marks: 20,
        questions: 5,
        description: 'Choose the correct option'
      }
    ]
  });

  const [generatedPaper, setGeneratedPaper] = useState(null);
  const [generatedPaperId, setGeneratedPaperId] = useState(null);
  const [loading, setLoading] = useState(false);

  const subjects = ['Mathematics', 'Physics', 'Chemistry', 'Computer Science', 'English'];
  const [courses, setCourses] = useState([]);
  const difficulties = [
    { value: 'easy', label: 'Easy' },
    { value: 'medium', label: 'Medium' },
    { value: 'hard', label: 'Hard' }
  ];

  const addSection = () => {
    const newSection = {
      id: Date.now(),
      name: 'New Section',
      marks: 0,
      questions: 0,
      description: ''
    };
    setPaperConfig(prev => ({
      ...prev,
      sections: [...prev.sections, newSection]
    }));
  };

  const removeSection = (id) => {
    setPaperConfig(prev => ({
      ...prev,
      sections: prev.sections.filter(section => section.id !== id)
    }));
  };

  const updateSection = (id, field, value) => {
    setPaperConfig(prev => ({
      ...prev,
      sections: prev.sections.map(section =>
        section.id === id ? { ...section, [field]: value } : section
      )
    }));
  };

  const generatePaper = async () => {
    setLoading(true);
    try {
      // Call the API to generate exam paper for the selected course
      const courseId = paperConfig.courseId;
      if (!courseId) {
        toast.error('Select a course to generate the paper for.');
        setLoading(false);
        return;
      }
      // ensure we include subject name too
      const subjectName = paperConfig.subject;
      const response = await api.ai.generateExamPaper(courseId, {
        subject: paperConfig.subject,
        difficulty: paperConfig.difficulty,
        duration_minutes: parseInt(paperConfig.duration),
        total_marks: parseInt(paperConfig.totalMarks),
        sections: paperConfig.sections.map(s => ({ name: s.name, questions: s.questions, marks: s.marks, description: s.description })),
        instructions: 'Answer all questions. Show your working where necessary.'
      });

      // Response should contain { id, paper_data }
      const paperId = response && (response.id || response.pk || (response.data && response.data.id));
      const paperData = response && (response.paper_data || (response.data && response.data.paper_data)) || null;
      const result = paperData ? paperData : generateFallbackPaper(subjectName, paperConfig);

      setGeneratedPaper(result);
      setGeneratedPaperId(paperId || null);
      toast.success('Exam paper generated successfully!');
      setLoading(false);
    } catch (error) {
      console.error('Error generating paper:', error);
      toast.error('Failed to generate exam paper');
      setLoading(false);
    }
  };

  // Fetch teacher's courses to populate subject dropdown
  useEffect(() => {
    let mounted = true;
    (async () => {
      try {
        const res = await api.courses.getCourses({ taught: true });
        // API returns { courses: [...] } or a list depending on implementation
        const list = res && res.courses ? res.courses : (Array.isArray(res) ? res : []);
        if (!mounted) return;
        setCourses(list);
        if (list && list.length && !paperConfig.courseId) {
          setPaperConfig(prev => ({ ...prev, courseId: list[0].id, subject: list[0].name || list[0].title }));
        }
      } catch (e) {
        console.warn('Failed to load teacher courses', e);
      }
    })();
    return () => { mounted = false; };
  }, []);

  const generateFallbackPaper = (subject, cfg) => {
    // Create subject-aware questions using simple heuristics
    const makeQuestion = (i, sectionName, subj, diff, marks) => {
      // Basic subject topic hints
      const topics = {
        mathematics: ['algebra', 'calculus', 'geometry', 'probability', 'statistics'],
        physics: ['kinematics', 'thermodynamics', 'optics', 'electromagnetism'],
        chemistry: ['stoichiometry', 'organic chemistry', 'thermodynamics', 'equilibrium'],
        'computer science': ['algorithms', 'data structures', 'databases', 'operating systems'],
        english: ['comprehension', 'essay writing', 'grammar', 'literature']
      };
      const s = (subj || '').toLowerCase();
      const pool = topics[s] || [subj || 'General Knowledge'];
      const topic = pool[i % pool.length];
      // Decide type by section name or marks
      const type = (sectionName && /multiple|mcq/i.test(sectionName)) ? 'mcq' : (marks <= 2 ? 'short' : 'long');
      if (type === 'mcq') {
        const options = ['A', 'B', 'C', 'D'].map((opt, idx) => `${opt}. Option about ${topic} (${idx+1})`);
        return { text: `Which statement about ${topic} is correct?`, marks, type, options };
      }
      if (type === 'short') return { text: `Explain briefly the concept of ${topic} in ${subj}.`, marks, type };
      return { text: `Discuss in detail the role of ${topic} within ${subj}, providing examples and applications.`, marks, type };
    };

    return {
      title: `${subject} Examination`,
      instructions: cfg.instructions || 'Answer all questions. Show your working where necessary.',
      subject: subject,
      difficulty: cfg.difficulty,
      duration_minutes: parseInt(cfg.duration),
      total_marks: parseInt(cfg.totalMarks) || 0,
      sections: cfg.sections.map((section, si) => {
        const qcount = Math.max(1, section.questions || 1);
        const per = qcount ? Math.max(1, Math.round((section.marks || 0) / qcount)) : 1;
        return {
          name: section.name,
          description: section.description,
          questions: Array.from({ length: qcount }, (_, i) => makeQuestion(i, section.name, subject, cfg.difficulty, per))
        };
      })
    };
  };

  const savePaper = async () => {
    try {
      if (generatedPaperId) {
        const res = await api.ai.updateExamPaper(generatedPaperId, { paper_data: generatedPaper });
        toast.success('Paper saved');
      } else {
        // Create new paper by calling generateExamPaper with existing paper data
        const courseId = paperConfig.courseId || null;
        if (!courseId) return toast.error('Select a course before saving');
        const resp = await api.ai.generateExamPaper(courseId, { paper_data: generatedPaper });
        const newId = resp && (resp.id || resp.pk || (resp.data && resp.data.id));
        setGeneratedPaperId(newId || null);
        toast.success('Paper created and saved');
      }
    } catch (e) {
      console.error('Failed to save paper', e);
      // show server provided message when available
      const msg = (e && e.message) || (e && e.data && e.data.detail) || 'Failed to save paper';
      toast.error(msg);
    }
  };

  const downloadWord = async () => {
    if (!generatedPaperId) return toast.error('No paper available to download');
    try {
      const res = await api.ai.downloadExamPaper(generatedPaperId);
      // Handle mock response which returns { filename, content }
      if (res && res.content) {
        const blob = new Blob([res.content], { type: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = res.filename || `exam_paper_${generatedPaperId}.docx`;
        a.click();
        URL.revokeObjectURL(url);
        return;
      }
      // Real response returns blob
      if (res && res.blob) {
        const blob = res.blob;
        let filename = `exam_paper_${generatedPaperId}.docx`;
        if (res.filename) {
          // try to parse Content-Disposition header value
          const m = /filename\s*=\s*"?([^";]+)"?/.exec(res.filename);
          if (m && m[1]) filename = m[1];
        }
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = filename || `exam_paper_${generatedPaperId}.docx`;
        a.click();
        URL.revokeObjectURL(url);
      }
    } catch (e) {
      console.error('Download failed', e);
      const msg = (e && e.message) || (e && e.data && e.data.detail) || 'Failed to download paper';
      toast.error(msg);
    }
  };

  const updateGeneratedField = (path, value) => {
    // simple nested update using path array
    setGeneratedPaper(prev => {
      if (!prev) return prev;
      const copy = JSON.parse(JSON.stringify(prev));
      let cur = copy;
      for (let i = 0; i < path.length - 1; i++) cur = cur[path[i]];
      cur[path[path.length - 1]] = value;
      return copy;
    });
  };

  return (
  <div className={`min-h-screen space-y-6 p-6 ${darkMode ? '' : ''}`}>
    <div>
      <h1 className={`text-3xl font-bold mb-2 ${darkMode ? '' : ''}`}>
        AI Paper Generator
      </h1>
      <p className={darkMode ? '' : ''}>
        Create examination papers with AI assistance
      </p>
    </div>
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
      {/* Paper Configuration */}
      <Card className={`p-6 ${darkMode ? 'bg-slate-800 border-slate-700' : 'bg-white border-slate-200'}`}>
        <div className="flex items-center space-x-3 mb-6">
          <FileText className={`w-6 h-6 ${darkMode ? 'text-orange-400' : 'text-orange-600'}`} />
          <h2 className={`text-xl font-semibold ${darkMode ? 'text-white' : 'text-slate-900'}`}>
            Paper Configuration
          </h2>
        </div>
        <div className="space-y-4">
          <div>
            <label className={`block text-sm font-medium mb-2 ${darkMode ? 'text-slate-300' : 'text-slate-700'}`}>
              Subject
            </label>
            <select
              value={paperConfig.subject}
              onChange={(e) => {
                const val = e.target.value;
                const matched = courses.find(c => (c.name || c.title) === val);
                setPaperConfig(prev => ({ ...prev, subject: val, courseId: matched ? matched.id : prev.courseId }));
              }}
              className={`w-full px-3 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-orange-500 ${
                darkMode ? 'bg-slate-700 border-slate-600 text-white' : 'bg-white border-slate-300 text-slate-900'
              }`}
            >
              {(courses && courses.length ? courses.map(c => ({ id: c.id, label: c.name || c.title })) : subjects.map(s => ({ id: s, label: s }))).map(subject => (
                <option key={subject.id} value={subject.label}>{subject.label}</option>
              ))}
            </select>
          </div>
          {(!courses || courses.length === 0) && (
            <p className={`mt-2 text-sm ${darkMode ? 'text-slate-400' : 'text-slate-600'}`}>You have no assigned courses; using generic subjects instead.</p>
          )}
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className={`block text-sm font-medium mb-2 ${darkMode ? 'text-slate-300' : 'text-slate-700'}`}>
                Difficulty
              </label>
              <select
                value={paperConfig.difficulty}
                onChange={(e) => setPaperConfig(prev => ({ ...prev, difficulty: e.target.value }))}
                className={`w-full px-3 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-orange-500 ${
                  darkMode ? 'bg-slate-700 border-slate-600 text-white' : 'bg-white border-slate-300 text-slate-900'
                }`}
              >
                {difficulties.map(diff => (
                  <option key={diff.value} value={diff.value}>{diff.label}</option>
                ))}
              </select>
            </div>
            <div>
              <label className={`block text-sm font-medium mb-2 ${darkMode ? 'text-slate-300' : 'text-slate-700'}`}>
                Duration (minutes)
              </label>
              <input
                type="number"
                value={paperConfig.duration}
                onChange={(e) => setPaperConfig(prev => ({ ...prev, duration: e.target.value }))}
                className={`w-full px-3 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-orange-500 ${
                  darkMode ? 'bg-slate-700 border-slate-600 text-white' : 'bg-white border-slate-300 text-slate-900'
                }`}
              />
            </div>
          </div>
          <div>
            <label className={`block text-sm font-medium mb-2 ${darkMode ? 'text-slate-300' : 'text-slate-700'}`}>
              Total Marks
            </label>
            <input
              type="number"
              value={paperConfig.totalMarks}
              onChange={(e) => setPaperConfig(prev => ({ ...prev, totalMarks: e.target.value }))}
              className={`w-full px-3 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-orange-500 ${
                darkMode ? 'bg-slate-700 border-slate-600 text-white' : 'bg-white border-slate-300 text-slate-900'
              }`}
            />
          </div>
          {/* Sections */}
          <div>
            <div className="flex items-center justify-between mb-4">
              <h3 className={`font-medium ${darkMode ? 'text-white' : 'text-slate-900'}`}>Sections</h3>
              <button
                onClick={addSection}
                className="flex items-center space-x-1 px-3 py-1 bg-orange-500 text-white rounded-lg text-sm hover:bg-orange-600 transition-colors"
              >
                <Plus className="w-4 h-4" />
                <span>Add Section</span>
              </button>
            </div>
            <div className="space-y-3">
              {paperConfig.sections.map((section) => (
                <div key={section.id} className={`border rounded-lg p-3 ${
                  darkMode ? 'border-slate-700 bg-slate-800/50' : 'border-slate-200 bg-white'
                }`}>
                  <div className="flex items-center justify-between mb-2">
                    <input
                      type="text"
                      value={section.name}
                      onChange={(e) => updateSection(section.id, 'name', e.target.value)}
                      className={`flex-1 px-2 py-1 border rounded focus:outline-none focus:ring-1 focus:ring-orange-500 ${
                        darkMode ? 'bg-slate-700 border-slate-600 text-white' : 'bg-white border-slate-300 text-slate-900'
                      }`}
                    />
                    <button
                      onClick={() => removeSection(section.id)}
                      className={`p-1 rounded ${
                        darkMode ? 'text-red-400 hover:bg-red-900/20' : 'text-red-500 hover:bg-red-50'
                      }`}
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                  <div className="grid grid-cols-2 gap-2 mb-2">
                    <div>
                      <label className={`text-xs ${darkMode ? 'text-slate-400' : 'text-slate-600'}`}>Marks</label>
                      <input
                        type="number"
                        value={section.marks}
                        onChange={(e) => updateSection(section.id, 'marks', parseInt(e.target.value))}
                        className={`w-full px-2 py-1 border rounded text-sm ${
                          darkMode ? 'bg-slate-700 border-slate-600 text-white' : 'bg-white border-slate-300 text-slate-900'
                        }`}
                      />
                    </div>
                    <div>
                      <label className={`text-xs ${darkMode ? 'text-slate-400' : 'text-slate-600'}`}>Questions</label>
                      <input
                        type="number"
                        value={section.questions}
                        onChange={(e) => updateSection(section.id, 'questions', parseInt(e.target.value))}
                        className={`w-full px-2 py-1 border rounded text-sm ${
                          darkMode ? 'bg-slate-700 border-slate-600 text-white' : 'bg-white border-slate-300 text-slate-900'
                        }`}
                      />
                    </div>
                  </div>
                  <input
                    type="text"
                    value={section.description}
                    onChange={(e) => updateSection(section.id, 'description', e.target.value)}
                    placeholder="Section description..."
                    className={`w-full px-2 py-1 border rounded text-sm focus:outline-none focus:ring-1 focus:ring-orange-500 ${
                      darkMode ? 'bg-slate-700 border-slate-600 text-white' : 'bg-white border-slate-300 text-slate-900'
                    }`}
                  />
                </div>
              ))}
            </div>
          </div>
          <button
            onClick={generatePaper}
            disabled={loading}
            className="w-full bg-gradient-to-r from-orange-500 to-amber-500 text-white py-3 rounded-lg font-medium hover:from-orange-600 hover:to-amber-600 disabled:opacity-50 transition-all duration-300 flex items-center justify-center space-x-2"
          >
            {loading ? (
              <>
                <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white"></div>
                <span>Generating Paper...</span>
              </>
            ) : (
              <>
                <Shuffle className="w-5 h-5" />
                <span>Generate Paper</span>
              </>
            )}
          </button>
        </div>
      </Card>

      {/* Paper Preview */}
      <Card className={`p-6 ${darkMode ? 'bg-slate-800 border-slate-700' : 'bg-white border-slate-200'}`}>
        <div className="flex items-center justify-between mb-6">
          <h2 className={`text-xl font-semibold ${darkMode ? 'text-white' : 'text-slate-900'}`}>
            Paper Preview
          </h2>
          {generatedPaper && (
              <div className="flex items-center space-x-2">
                <button onClick={savePaper} className="flex items-center space-x-2 px-4 py-2 bg-blue-500 text-white rounded-lg hover:bg-blue-600 transition-colors">
                  <span>Save</span>
                </button>
                <button onClick={downloadWord} className="flex items-center space-x-2 px-4 py-2 bg-green-500 text-white rounded-lg hover:bg-green-600 transition-colors">
                  <Download className="w-4 h-4" />
                  <span>Download Word</span>
                </button>
              </div>
          )}
        </div>
        {generatedPaper ? (
          <div className="space-y-6">
            <div className={`text-center border-b pb-4 ${
              darkMode ? 'border-slate-700' : 'border-slate-200'
            }`}>
              <h3 className={`text-2xl font-bold ${darkMode ? 'text-white' : 'text-slate-900'}`}>
                {generatedPaper.title}
              </h3>
              <p className={`mt-2 ${darkMode ? 'text-slate-400' : 'text-slate-600'}`}>
                Time: {paperConfig.duration} minutes | Total Marks: {paperConfig.totalMarks}
              </p>
            </div>
            <div>
              <h4 className={`font-medium mb-2 ${darkMode ? 'text-white' : 'text-slate-900'}`}>
                Instructions:
              </h4>
              <p className={`text-sm ${darkMode ? 'text-slate-400' : 'text-slate-600'}`}>
                {generatedPaper.instructions}
              </p>
            </div>
            {generatedPaper.sections.map((section, sectionIndex) => (
              <div key={sectionIndex} className={`border rounded-lg p-4 ${
                darkMode ? 'border-slate-700 bg-slate-800/50' : 'border-slate-200 bg-white'
              }`}>
                <div className="flex items-center justify-between mb-3">
                  <h5 className={`font-medium ${darkMode ? 'text-white' : 'text-slate-900'}`}>{section.name}</h5>
                  <input type="number" value={section.marks || 0} onChange={(e) => updateGeneratedField(['sections', sectionIndex, 'marks'], Number(e.target.value))} className="w-24 px-2 py-1 border rounded text-sm" />
                </div>
                <textarea value={section.description || ''} onChange={(e) => updateGeneratedField(['sections', sectionIndex, 'description'], e.target.value)} className={`w-full px-2 py-1 border rounded text-sm mb-3 ${darkMode ? 'bg-slate-700 border-slate-600 text-white' : 'bg-white border-slate-300 text-slate-900'}`} />
                <div className="space-y-3">
                  {section.questions.map((question, qIndex) => (
                    <div key={qIndex} className="text-sm">
                      <div className="flex items-center justify-between mb-1">
                        <div className={`font-medium ${darkMode ? 'text-white' : 'text-slate-900'}`}>Q{qIndex + 1}.</div>
                        <input type="number" value={question.marks || 0} onChange={(e) => updateGeneratedField(['sections', sectionIndex, 'questions', qIndex, 'marks'], Number(e.target.value))} className="w-20 px-2 py-1 border rounded text-sm" />
                      </div>
                      <textarea value={question.text || ''} onChange={(e) => updateGeneratedField(['sections', sectionIndex, 'questions', qIndex, 'text'], e.target.value)} className={`w-full px-2 py-1 border rounded text-sm mb-2 ${darkMode ? 'bg-slate-700 border-slate-600 text-white' : 'bg-white border-slate-300 text-slate-900'}`} />
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="text-center py-12 text-slate-500 dark:text-slate-400">
            <FileText className="w-16 h-16 mx-auto mb-4 opacity-50" />
            <p>Configure and generate a paper to see preview</p>
          </div>
        )}
      </Card>
    </div>
  </div>
);
}