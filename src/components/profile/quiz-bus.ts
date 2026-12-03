"use client";
/* Event kecil: Settings -> QuizModal (dipasang di AppChrome). */
export const QUIZ_EVENT = "studex:open-quiz";
export const openQuiz = () => window.dispatchEvent(new Event(QUIZ_EVENT));
