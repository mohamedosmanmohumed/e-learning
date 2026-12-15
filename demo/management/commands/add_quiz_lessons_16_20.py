from django.core.management.base import BaseCommand
from demo.models import Course, Module, Quiz, Question, Answer


class Command(BaseCommand):
    help = 'Add the New Concept English quiz to the Lessons 16-20 module'

    def handle(self, *args, **options):
        # Get the course and module
        try:
            course = Course.objects.get(id=5, title='New Concept English Book 1')
            # Try to find the module with Lessons 16-20
            module = Module.objects.filter(course=course, title__icontains='Lessons 16').first()
            if not module:
                raise Module.DoesNotExist
        except (Course.DoesNotExist, Module.DoesNotExist):
            self.stdout.write(self.style.ERROR('Course or module not found. Please ensure "New Concept English Book 1" with "Lessons 16-20" module exists.'))
            return

        # Create or update the quiz
        quiz, created = Quiz.objects.get_or_create(
            module=module,
            defaults={
                'title': 'Simple Quiz: Lessons 55–74',
                'description': 'Test your knowledge of Lessons 55-74',
                'pass_percentage': 60
            }
        )

        if created:
            self.stdout.write(self.style.SUCCESS(f'Created quiz: {quiz.title}'))
        else:
            self.stdout.write(self.style.WARNING(f'Quiz already exists: {quiz.title}'))
            # Clear existing questions
            quiz.questions.all().delete()
            self.stdout.write(self.style.WARNING('Cleared existing questions'))

        # Part A: Multiple Choice Questions
        part_a_questions = [
            {
                'question_text': '1. Mrs. Sawyer usually _____ her lunch at noon.',
                'question_type': 'multiple_choice',
                'answers': [
                    ('a) eat', False),
                    ('b) eats', True),
                    ('c) eating', False),
                ]
            },
            {
                'question_text': '2. The children usually go to school by car, but today they _____ to school on foot.',
                'question_type': 'multiple_choice',
                'answers': [
                    ('a) go', False),
                    ('b) are going', True),
                    ('c) goes', False),
                ]
            },
            {
                'question_text': '3. I haven\'t got _____ sugar or jam.',
                'question_type': 'multiple_choice',
                'answers': [
                    ('a) any', True),
                    ('b) many', False),
                    ('c) a', False),
                ]
            },
            {
                'question_text': '4. "Were you at the butcher\'s yesterday?" "Yes, I _____."',
                'question_type': 'multiple_choice',
                'answers': [
                    ('a) was', True),
                    ('b) were', False),
                    ('c) am', False),
                ]
            },
            {
                'question_text': '5. He _____ me four times yesterday.',
                'question_type': 'multiple_choice',
                'answers': [
                    ('a) telephone', False),
                    ('b) telephoned', True),
                    ('c) telephoning', False),
                ]
            },
            {
                'question_text': '6. She smiled _____ and opened the door.',
                'question_type': 'multiple_choice',
                'answers': [
                    ('a) pleasant', False),
                    ('b) pleasantly', True),
                    ('c) pleasure', False),
                ]
            },
        ]

        # Part B: Fill in the Blanks
        part_b_questions = [
            {
                'question_text': '7. I am going to see him _____ five o\'clock.',
                'question_type': 'fill_blank',
                'answers': [
                    ('a) at', True),
                    ('b) on', False),
                    ('c) in', False),
                ]
            },
            {
                'question_text': '8. It is often cold _____ February.',
                'question_type': 'fill_blank',
                'answers': [
                    ('a) at', False),
                    ('b) on', False),
                    ('c) in', True),
                ]
            },
            {
                'question_text': '9. Can you come _____ Monday?',
                'question_type': 'fill_blank',
                'answers': [
                    ('a) at', False),
                    ('b) on', True),
                    ('c) in', False),
                ]
            },
            {
                'question_text': '10. We haven\'t got _____ tea or coffee.',
                'question_type': 'fill_blank',
                'answers': [
                    ('a) much', True),
                    ('b) many', False),
                    ('c) a', False),
                ]
            },
            {
                'question_text': '11. We haven\'t got _____ tomatoes.',
                'question_type': 'fill_blank',
                'answers': [
                    ('a) much', False),
                    ('b) many', True),
                    ('c) a', False),
                ]
            },
        ]

        # Part C: Choose the Best Word
        part_c_questions = [
            {
                'question_text': '12. He shaved hurriedly this morning and cut himself _____. (badly / slowly)',
                'question_type': 'word_choice',
                'answers': [
                    ('a) badly', True),
                    ('b) slowly', False),
                ]
            },
            {
                'question_text': '13. The bus went _____ yesterday afternoon, so we arrived home late. (slowly / quickly)',
                'question_type': 'word_choice',
                'answers': [
                    ('a) slowly', True),
                    ('b) quickly', False),
                ]
            },
            {
                'question_text': '14. Jimmy feels ill, so he must _____ in bed. (stay / run)',
                'question_type': 'word_choice',
                'answers': [
                    ('a) stay', True),
                    ('b) run', False),
                ]
            },
            {
                'question_text': '15. We are going to spend three days in the _____ for the weekend. (country / kettle)',
                'question_type': 'word_choice',
                'answers': [
                    ('a) country', True),
                    ('b) kettle', False),
                ]
            },
        ]

        # Part D: Short Grammar & Sentence Practice
        part_d_questions = [
            {
                'question_text': '16. She usually drinks tea in the morning, but this morning she _____ coffee.',
                'question_type': 'fill_blank',
                'answers': [
                    ('a) drink', False),
                    ('b) is drinking', True),
                    ('c) drinking', False),
                ]
            },
            {
                'question_text': '17. I _____ a glass of milk this morning.',
                'question_type': 'fill_blank',
                'answers': [
                    ('a) have', False),
                    ('b) had', True),
                    ('c) having', False),
                ]
            },
            {
                'question_text': '18. He _____ his pen a minute ago.',
                'question_type': 'fill_blank',
                'answers': [
                    ('a) find', False),
                    ('b) found', True),
                    ('c) finding', False),
                ]
            },
            {
                'question_text': '19. He read the phrase _____.',
                'question_type': 'fill_blank',
                'answers': [
                    ('a) slow', False),
                    ('b) slowly', True),
                ]
            },
        ]

        # Combine all questions
        all_questions = part_a_questions + part_b_questions + part_c_questions + part_d_questions

        # Add questions to the quiz
        for idx, q_data in enumerate(all_questions, start=1):
            question = Question.objects.create(
                quiz=quiz,
                question_text=q_data['question_text'],
                question_type=q_data['question_type'],
                order=idx
            )
            self.stdout.write(f'Created question {idx}: {q_data["question_text"][:50]}...')

            # Add answers
            for ans_idx, (ans_text, is_correct) in enumerate(q_data['answers']):
                Answer.objects.create(
                    question=question,
                    answer_text=ans_text,
                    is_correct=is_correct,
                    order=ans_idx
                )

        self.stdout.write(self.style.SUCCESS(f'Successfully added {len(all_questions)} questions to the quiz!'))
