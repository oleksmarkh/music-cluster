import os
import re

from mutagen import MutagenError
from mutagen.mp3 import MP3

from utils import effects
from utils import formatters


class FileData:
    def __init__(self, name):
        self.name = name
        self.ext = os.path.splitext(name)[1][1:].lower()
        self.tags = {}

    def is_mp3(self):
        return self.ext == 'mp3'

    def has_tags(self):
        return len(self.tags) > 0

    def has_valid_name(self):
        valid_filename = r"{:0>2} - {}.{}".format(self.tags.get('TRCK', ''),
                                                  self.tags.get('TIT2', ''),
                                                  self.ext)

        return self.name == valid_filename


class Lister:
    # number of spaces to indent (marking nesting)
    offset_length = 2

    # see http://id3.org/id3v2.4.0-frames
    tag_frames = ('TPE1',  # artist
                  'TDRC',  # year
                  'TALB',  # album
                  'TCON',  # genre
                  'TRCK',  # track number
                  'TIT2')  # title

    @staticmethod
    def max_tags_length(files):
        tags_length = {}

        for file_data in files:
            for frame, tag in file_data.tags.items():
                length = len(tag)
                if length > tags_length.get(frame, 0):
                    tags_length[frame] = length

        return tags_length

    def __init__(self,
                 to_disable_effects=False,
                 to_print_tags=False,
                 to_validate=False):
        self.effects_enabled = not to_disable_effects
        self.to_print_tags = to_print_tags
        self.to_validate = to_validate
        self.tag_separator = self.highlight(u" \u2758 ", 'grey')

    def list(self, dir_path, offset=0, depth=None):
        """
        Prints file/folder data recursively

        To have all tags printed in columns (by folders):
        collecting each file data and printing all of them afterwards.
        """

        if depth == 0:
            return

        self._list_folder(dir_path, offset, depth, None)

    def _list_folder(self, dir_path, offset, depth, folder_name):
        files = []
        folders = []
        durations = []

        for file_name in sorted(os.listdir(dir_path)):
            file_path = os.path.join(dir_path, file_name)

            if os.path.isdir(file_path):
                folders.append((file_name, file_path))
                continue

            file_data = FileData(file_name)

            if file_data.is_mp3() and (folder_name or self.to_print_tags):
                try:
                    audio = MP3(file_path)
                except (MutagenError, OSError):
                    pass  # Still list unreadable files, without counting them.
                else:
                    durations.append(audio.info.length)
                    if self.to_print_tags:
                        file_data.tags = self.collect_file_tags(audio)

            files.append(file_data)

        if folder_name:
            if durations:
                minutes, seconds = divmod(int(sum(durations)), 60)
                folder_name += " ({}, {}:{:02d})".format(
                    len(durations), minutes, seconds)
            self.print_offset(offset - 1)
            print(self.highlight(folder_name, 'bold'))

        for name, path in folders:
            if depth == 1:
                self.print_offset(offset)
                print(self.highlight(name, 'bold'))
            else:
                self._list_folder(path, offset + 1,
                                  None if depth is None else depth - 1, name)

        folder_tags_length = self.max_tags_length(files)
        for file_data in files:
            self.print_offset(offset)
            self.print_file_data(file_data, folder_tags_length)

    def highlight(self, text, *effect):
        return effects.apply(text, *effect) if self.effects_enabled else text

    def get_filename_color(self, file_data):
        return 'green' if (all([self.to_validate,
                                file_data.is_mp3(),
                                file_data.has_tags(),
                                file_data.has_valid_name()])) else \
               effects.get_ext_color(file_data.ext)

    def collect_file_tags(self, audio):
        return dict({frame: self.retrieve_tag(audio, frame)
                     for frame in self.tag_frames
                     if frame in audio},
                    **{'duration': formatters.to_time_str(audio.info.length)})

    def retrieve_tag(self, audio, frame):
        # e.g. "audio['TDRC']" has "ID3TimeStamp" type
        tag = str(audio[frame].text[0])

        # removing a "total" part (in case of "current/total" format)
        # and leading zeros
        if frame == 'TRCK':
            tag = re.sub('^0*|/.*', "", tag)

        return tag

    def print_offset(self, offset):
        print(" " * self.offset_length * offset, end="")

    def print_file_data(self, file_data, tags_length):
        if file_data.has_tags():
            for frame in self.tag_frames + ('duration',):
                tag = file_data.tags.get(frame, "")
                align = '>' if frame in ('TRCK', 'duration') else '<'
                length = tags_length.get(frame, 0)

                print(u"{0:{1}{2}}".format(tag, align, length),
                      end=self.tag_separator)

        print(self.highlight(file_data.name,
                             self.get_filename_color(file_data)))
