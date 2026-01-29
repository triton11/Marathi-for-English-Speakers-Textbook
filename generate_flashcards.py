#!/usr/bin/env python3
"""
Generate Anki flashcard CSVs from Marathi textbook chapters.
Each CSV contains single words with: Chapter, English Word, Marathi Phonetic Pronunciation
"""

import os
import re
import csv
from pathlib import Path

TEXTBOOK_DIR = Path("/Users/tristrum/Desktop/MarathiTextbook/textbook")
OUTPUT_DIR = Path("/Users/tristrum/Desktop/MarathiTextbook/flashcards")

# Chapter files to process (in order)
CHAPTER_FILES = [
    "PART-1-FOUNDATIONS/01-devanagari-script.md",
    "PART-1-FOUNDATIONS/02-pronunciation-guide.md",
    "PART-1-FOUNDATIONS/03-sentence-structure-sov.md",
    "PART-2-GRAMMAR/04-pronouns-and-three-genders.md",
    "PART-2-GRAMMAR/05-inclusive-exclusive-we.md",
    "PART-2-GRAMMAR/06-verb-to-be-aahe.md",
    "PART-2-GRAMMAR/07-possessives.md",
    "PART-2-GRAMMAR/08-numbers-1-to-100.md",
    "PART-2-GRAMMAR/09-adjectives-and-agreement.md",
    "PART-2-GRAMMAR/10-verbs-present-tense.md",
    "PART-2-GRAMMAR/11-verbs-past-tense.md",
    "PART-2-GRAMMAR/12-question-words.md",
    "PART-2-GRAMMAR/13-negation.md",
    "PART-2-GRAMMAR/14-commands-imperatives.md",
    "PART-2-GRAMMAR/15-postpositions-and-cases.md",
    "PART-2-GRAMMAR/16-conjunctions.md",
    "PART-2-GRAMMAR/17-comparisons.md",
    "PART-2-GRAMMAR/18-adverbs.md",
    "PART-3-THEMES/19-greetings-and-introductions.md",
    "PART-3-THEMES/20-family-and-relationships.md",
    "PART-3-THEMES/21-countries-and-languages.md",
    "PART-3-THEMES/22-food-and-restaurants.md",
    "PART-3-THEMES/23-shopping-and-prices.md",
    "PART-3-THEMES/24-travel-and-directions.md",
    "PART-3-THEMES/25-hotel-and-accommodation.md",
    "PART-3-THEMES/26-nature-and-places.md",
    "PART-3-THEMES/27-work-and-professions.md",
    "PART-3-THEMES/28-time-and-schedule.md",
    "PART-3-THEMES/29-health-and-body.md",
    "PART-3-THEMES/30-common-expressions.md",
    "PART-3-THEMES/31-school-and-learning.md",
    "PART-3-THEMES/32-animals-at-the-zoo.md",
    "PART-3-THEMES/33-sports-and-activities.md",
    "PART-3-THEMES/34-entertainment-and-going-out.md",
    "PART-3-THEMES/35-colors.md",
    "PART-3-THEMES/36-feelings-and-emotions.md",
    "PART-3-THEMES/37-home-and-housework.md",
    "PART-3-THEMES/38-banking-and-post-office.md",
    "PART-3-THEMES/39-weather-and-seasons.md",
    "PART-3-THEMES/40-city-life-and-sightseeing.md",
]


def is_single_word(text: str) -> bool:
    """Check if the text represents a single word (not a phrase)."""
    text = text.strip()

    # Skip empty strings
    if not text:
        return False

    # Skip if it contains "and" as a word connector
    if " and " in text.lower() or " & " in text:
        return False

    # Skip possessive phrases (my, your, his, her, etc.)
    possessive_starters = ["my ", "your ", "his ", "her ", "their ", "our ", "its "]
    for starter in possessive_starters:
        if text.lower().startswith(starter):
            return False

    # Skip if it's clearly a sentence (contains common sentence patterns)
    sentence_indicators = [
        " is ", " are ", " am ", " was ", " were ",
        " the ", " a ", " an ",
        "?", "!",
        " my ", " your ", " his ", " her ", " their ", " our ",
        " to ", " from ", " in ", " on ", " at ",
        "'s ",  # possessives like "girlfriend's"
    ]
    text_lower = text.lower()
    for indicator in sentence_indicators:
        if indicator in text_lower:
            return False

    # Count actual words (split by space, ignore parenthetical content for counting)
    # Remove parenthetical content for word counting
    text_for_counting = re.sub(r'\([^)]*\)', '', text).strip()
    words = text_for_counting.split()

    # Only allow 1 word (with optional parenthetical clarification)
    # Exception: allow compound words with "/" like "son / boy"
    if len(words) > 1:
        # Check if it's a simple alternative like "son / boy" or "uncle/aunt"
        if "/" in text_for_counting:
            # Split by / and check each part
            parts = [p.strip() for p in text_for_counting.split("/")]
            # Each part should be a single word
            for part in parts:
                if len(part.split()) > 1:
                    return False
        else:
            return False

    # Skip entries with parenthetical explanations that are long
    if "(" in text and len(text) > 30:
        return False

    # Skip numbered entries like "1 [one]"
    if re.match(r'^\d+\s*\[', text):
        return False

    return True


def clean_phonetic(phonetic: str) -> str:
    """Clean the phonetic pronunciation."""
    # Remove leading/trailing whitespace
    phonetic = phonetic.strip()

    # Remove parenthetical prefixes like (tō), (tī), (tē)
    phonetic = re.sub(r'^\([^)]+\)\s*', '', phonetic)

    return phonetic


def clean_english(english: str) -> str:
    """Clean the English translation."""
    english = english.strip()

    # Remove audio links [▶](...)
    english = re.sub(r'\[▶\]\([^)]*\)', '', english)

    # Remove markdown links but keep text
    english = re.sub(r'\[([^\]]+)\]\([^)]*\)', r'\1', english)

    # Remove leading "the "
    if english.lower().startswith("the "):
        english = english[4:]

    return english.strip()


def extract_chapter_name(filepath: str) -> str:
    """Extract a clean chapter name from the file path."""
    # Get filename without extension
    filename = os.path.basename(filepath).replace('.md', '')

    # Convert to title case and clean up
    # e.g., "01-devanagari-script" -> "01 Devanagari Script"
    parts = filename.split('-')
    chapter_num = parts[0]
    chapter_name = ' '.join(word.capitalize() for word in parts[1:])

    return f"Chapter {chapter_num}: {chapter_name}"


def parse_markdown_tables(content: str) -> list[tuple[str, str]]:
    """
    Parse markdown tables and extract (phonetic, english) pairs.
    Returns list of (phonetic, english) tuples for single words only.
    """
    words = []

    # Find all table rows
    lines = content.split('\n')

    in_table = False
    header_indices = {}  # Map column names to indices
    table_type = None  # 'standard' or 'number'

    for line in lines:
        line = line.strip()

        # Check if this is a table row
        if line.startswith('|') and line.endswith('|'):
            # Replace escaped pipes \| with a placeholder before splitting
            line_processed = line.replace('\\|', '〈PIPE〉')
            cells = [cell.strip().replace('〈PIPE〉', '|') for cell in line_processed.split('|')[1:-1]]

            # Check if this is a header row
            if not in_table:
                # Look for relevant columns
                header_lower = [c.lower() for c in cells]

                phonetic_idx = None
                english_idx = None
                number_idx = None

                for idx, h in enumerate(header_lower):
                    if 'phonetic' in h:
                        phonetic_idx = idx
                    elif 'english' in h:
                        english_idx = idx
                    elif h == 'number':
                        number_idx = idx

                # Standard vocabulary table
                if phonetic_idx is not None and english_idx is not None:
                    header_indices = {'phonetic': phonetic_idx, 'english': english_idx}
                    table_type = 'standard'
                    in_table = True
                # Numbers table (Number | Phonetic | Marathi | ...)
                elif phonetic_idx is not None and number_idx is not None:
                    header_indices = {'phonetic': phonetic_idx, 'number': number_idx}
                    table_type = 'number'
                    in_table = True
                # Adjective tables (Masculine | Feminine | Neuter | English)
                elif 'english' in header_lower and ('masculine' in header_lower or 'male' in header_lower):
                    english_idx = header_lower.index('english')
                    masc_idx = header_lower.index('masculine') if 'masculine' in header_lower else header_lower.index('male')
                    header_indices = {'english': english_idx, 'masculine': masc_idx}
                    table_type = 'adjective'
                    in_table = True
                continue

            # Skip separator row
            if all(c.replace('-', '').replace(':', '').strip() == '' for c in cells):
                continue

            # Extract data from row
            if header_indices and len(cells) > max(header_indices.values()):
                if table_type == 'standard':
                    phonetic = cells[header_indices['phonetic']]
                    english = cells[header_indices['english']]

                    # Clean the values
                    phonetic = clean_phonetic(phonetic)
                    english = clean_english(english)

                    # Only add if it's a single word and both fields are present
                    if phonetic and english and is_single_word(english):
                        words.append((phonetic, english))

                elif table_type == 'adjective':
                    # Adjective table: Masculine | Feminine | Neuter | English
                    # Cells contain "phonetic | devanagari" format (pipe was escaped in original markdown)
                    masculine_cell = cells[header_indices['masculine']]
                    english = cells[header_indices['english']]

                    # Extract phonetic from "mōṭhā | मोठा" format
                    if '|' in masculine_cell:
                        parts = masculine_cell.split('|')
                        phonetic = parts[0].strip()
                    else:
                        phonetic = masculine_cell.strip()

                    english = clean_english(english)

                    if phonetic and english and is_single_word(english):
                        words.append((phonetic, english))

                elif table_type == 'number':
                    phonetic = cells[header_indices['phonetic']]
                    number = cells[header_indices['number']]

                    # Clean phonetic
                    phonetic = clean_phonetic(phonetic)

                    # Skip numbers in bracket format like "1 [ēka]"
                    if '[' in phonetic:
                        continue

                    # Create English from number (e.g., "one", "two", etc.)
                    number_words = {
                        '1': 'one', '2': 'two', '3': 'three', '4': 'four', '5': 'five',
                        '6': 'six', '7': 'seven', '8': 'eight', '9': 'nine', '10': 'ten',
                        '11': 'eleven', '12': 'twelve', '13': 'thirteen', '14': 'fourteen',
                        '15': 'fifteen', '16': 'sixteen', '17': 'seventeen', '18': 'eighteen',
                        '19': 'nineteen', '20': 'twenty', '21': 'twenty-one', '22': 'twenty-two',
                        '23': 'twenty-three', '24': 'twenty-four', '25': 'twenty-five',
                        '26': 'twenty-six', '27': 'twenty-seven', '28': 'twenty-eight',
                        '29': 'twenty-nine', '30': 'thirty', '31': 'thirty-one',
                        '32': 'thirty-two', '33': 'thirty-three', '34': 'thirty-four',
                        '35': 'thirty-five', '36': 'thirty-six', '37': 'thirty-seven',
                        '38': 'thirty-eight', '39': 'thirty-nine', '40': 'forty',
                        '41': 'forty-one', '42': 'forty-two', '43': 'forty-three',
                        '44': 'forty-four', '45': 'forty-five', '46': 'forty-six',
                        '47': 'forty-seven', '48': 'forty-eight', '49': 'forty-nine',
                        '50': 'fifty', '51': 'fifty-one', '52': 'fifty-two', '53': 'fifty-three',
                        '54': 'fifty-four', '55': 'fifty-five', '56': 'fifty-six',
                        '57': 'fifty-seven', '58': 'fifty-eight', '59': 'fifty-nine',
                        '60': 'sixty', '61': 'sixty-one', '62': 'sixty-two', '63': 'sixty-three',
                        '64': 'sixty-four', '65': 'sixty-five', '66': 'sixty-six',
                        '67': 'sixty-seven', '68': 'sixty-eight', '69': 'sixty-nine',
                        '70': 'seventy', '71': 'seventy-one', '72': 'seventy-two',
                        '73': 'seventy-three', '74': 'seventy-four', '75': 'seventy-five',
                        '76': 'seventy-six', '77': 'seventy-seven', '78': 'seventy-eight',
                        '79': 'seventy-nine', '80': 'eighty', '81': 'eighty-one',
                        '82': 'eighty-two', '83': 'eighty-three', '84': 'eighty-four',
                        '85': 'eighty-five', '86': 'eighty-six', '87': 'eighty-seven',
                        '88': 'eighty-eight', '89': 'eighty-nine', '90': 'ninety',
                        '91': 'ninety-one', '92': 'ninety-two', '93': 'ninety-three',
                        '94': 'ninety-four', '95': 'ninety-five', '96': 'ninety-six',
                        '97': 'ninety-seven', '98': 'ninety-eight', '99': 'ninety-nine',
                        '100': 'one hundred'
                    }

                    english = number_words.get(number.strip(), '')

                    if phonetic and english:
                        words.append((phonetic, english))
        else:
            # Reset table state when we leave a table
            in_table = False
            header_indices = {}
            table_type = None

    return words


def process_chapter(chapter_path: str) -> list[tuple[str, str, str]]:
    """
    Process a chapter file and return flashcard data.
    Returns list of (chapter, english, phonetic) tuples.
    """
    filepath = TEXTBOOK_DIR / chapter_path

    if not filepath.exists():
        print(f"Warning: File not found: {filepath}")
        return []

    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    chapter_name = extract_chapter_name(chapter_path)
    words = parse_markdown_tables(content)

    # Create flashcard entries with chapter name
    flashcards = []
    seen = set()  # Track seen (english, phonetic) pairs to avoid duplicates

    for phonetic, english in words:
        key = (english.lower(), phonetic.lower())
        if key not in seen:
            seen.add(key)
            flashcards.append((chapter_name, english, phonetic))

    return flashcards


def write_csv(flashcards: list[tuple[str, str, str]], output_path: Path):
    """Write flashcards to CSV file."""
    with open(output_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['Chapter', 'English Word', 'Marathi Phonetic Pronunciation'])
        for card in flashcards:
            writer.writerow(card)


def main():
    # Create output directory
    OUTPUT_DIR.mkdir(exist_ok=True)

    total_cards = 0

    for chapter_path in CHAPTER_FILES:
        flashcards = process_chapter(chapter_path)

        if flashcards:
            # Generate output filename
            filename = os.path.basename(chapter_path).replace('.md', '.csv')
            output_path = OUTPUT_DIR / filename

            write_csv(flashcards, output_path)
            print(f"Created {output_path.name}: {len(flashcards)} cards")
            total_cards += len(flashcards)
        else:
            print(f"No vocabulary found in {chapter_path}")

    print(f"\nTotal: {total_cards} flashcards across {len(CHAPTER_FILES)} chapters")
    print(f"Output directory: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
