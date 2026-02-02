#include "MuteButtonLookAndFeel.h"
#include "../../misc/ColorMap.h"

MuteButtonLookAndFeel::MuteButtonLookAndFeel()
	: MainLookAndFeel() {
	/** Button - Material Amber for Mute */
	this->setColour(juce::TextButton::ColourIds::buttonColourId,
		ColorMap::getInstance()->get("ThemeColorB2"));
	this->setColour(juce::TextButton::ColourIds::buttonOnColourId,
		juce::Colour(0xFFFFC107).withAlpha(0.87f));  /** Material Amber 500 */
	this->setColour(juce::TextButton::ColourIds::textColourOffId,
		ColorMap::getInstance()->get("ThemeColorB8"));
	this->setColour(juce::TextButton::ColourIds::textColourOnId,
		ColorMap::getInstance()->get("ThemeColorB1"));  /** Dark text on amber */
}
