/*
 * SPDX-FileCopyrightText: 2014 Hugo Pereira Da Costa <hugo.pereira@free.fr>
 *
 * SPDX-License-Identifier: GPL-2.0-or-later
 *
 * Flexoki-Rams: the drawing is adapted from Darkly 0.6.3 (https://github.com/Bali10050/Darkly), GPL-2.0-or-later.
 */

#include "breezehelper.h"

#include "breezeboxshadowrenderer.h"

#include "breeze.h"
#include "breezepropertynames.h"

#include <KColorScheme>
#include <KColorUtils>
#include <KIconLoader>
#include <KWindowSystem>
#include <qobject.h>
#if __has_include(<KX11Extras>)
#include <KX11Extras>
#endif

#include <QApplication>
#include <QDockWidget>
#include <QFileInfo>
#include <QMainWindow>
#include <QMdiArea>
#include <QMenuBar>
#include <QPainter>
#include <QStyleOption>
#include <QTreeView>
#include <QWindow>

#include <QDialog>
#include <algorithm>
#include <cmath>

namespace Breeze
{
//* contrast for arrow and treeline rendering
static const qreal arrowShade = 0.15;

static const qreal highlightBackgroundAlpha = Metrics::Blend_Value;


PaletteChangedEventFilter::PaletteChangedEventFilter(Helper *helper)
    : QObject(helper)
    , _helper(helper)
{
}

bool PaletteChangedEventFilter::eventFilter(QObject *watched, QEvent *event)
{
    if (event->type() != QEvent::ApplicationPaletteChange || watched != qApp) {
        return QObject::eventFilter(watched, event);
    }
    if (!qApp->property("KDE_COLOR_SCHEME_PATH").isValid()) {
        return QObject::eventFilter(watched, event);
    }
    const auto path = qApp->property("KDE_COLOR_SCHEME_PATH").toString();
    if (!path.isEmpty()) {
        KConfig config(path, KConfig::SimpleConfig);
        KConfigGroup group(config.group(QStringLiteral("WM")));
        const QPalette palette(QApplication::palette());
        _helper->_activeTitleBarColor = group.readEntry("activeBackground", palette.color(QPalette::Active, QPalette::Highlight));
        _helper->_activeTitleBarTextColor = group.readEntry("activeForeground", palette.color(QPalette::Active, QPalette::HighlightedText));
        _helper->_inactiveTitleBarColor = group.readEntry("inactiveBackground", palette.color(QPalette::Disabled, QPalette::Highlight));
        _helper->_inactiveTitleBarTextColor = group.readEntry("inactiveForeground", palette.color(QPalette::Disabled, QPalette::HighlightedText));
    }
    return QObject::eventFilter(watched, event);
}

//____________________________________________________________________
Helper::Helper(KSharedConfig::Ptr config)
    : QObject()
    , _config(std::move(config))
    , _kwinConfig(KSharedConfig::openConfig("kwinrc"))
    , _eventFilter(new PaletteChangedEventFilter(this))
{
}

//____________________________________________________________________
KSharedConfig::Ptr Helper::config() const
{
    return _config;
}

//____________________________________________________________________
void Helper::loadConfig()
{
    _viewFocusBrush = KStatefulBrush(KColorScheme::View, KColorScheme::FocusColor);
    _viewHoverBrush = KStatefulBrush(KColorScheme::View, KColorScheme::HoverColor);
    _viewNegativeTextBrush = KStatefulBrush(KColorScheme::View, KColorScheme::NegativeText);
    _viewNeutralTextBrush = KStatefulBrush(KColorScheme::View, KColorScheme::NeutralText);

    const QPalette palette(QApplication::palette());
    _config->reparseConfiguration();
    _kwinConfig->reparseConfiguration();
    _cachedAutoValid = false;

    KConfigGroup globalGroup(_config->group(QStringLiteral("WM")));
    _activeTitleBarColor = globalGroup.readEntry("activeBackground", palette.color(QPalette::Active, QPalette::Highlight));
    _activeTitleBarTextColor = globalGroup.readEntry("activeForeground", palette.color(QPalette::Active, QPalette::HighlightedText));
    _inactiveTitleBarColor = globalGroup.readEntry("inactiveBackground", palette.color(QPalette::Disabled, QPalette::Highlight));
    _inactiveTitleBarTextColor = globalGroup.readEntry("inactiveForeground", palette.color(QPalette::Disabled, QPalette::HighlightedText));
#if QT_VERSION >= QT_VERSION_CHECK(6, 0, 0)
    _contrastBias = KColorScheme::frameContrast();
#else
    _contrastBias = 0.2;
#endif

    if (const QString colorSchemePath = qApp->property("KDE_COLOR_SCHEME_PATH").toString(); !colorSchemePath.isEmpty()) {
        KConfig config(colorSchemePath, KConfig::SimpleConfig);
        KConfigGroup appGroup(config.group(QStringLiteral("WM")));
        _activeTitleBarColor = appGroup.readEntry("activeBackground", _activeTitleBarColor);
        _activeTitleBarTextColor = appGroup.readEntry("activeForeground", _activeTitleBarTextColor);
        _inactiveTitleBarColor = appGroup.readEntry("inactiveBackground", _inactiveTitleBarColor);
        _inactiveTitleBarTextColor = appGroup.readEntry("inactiveForeground", _inactiveTitleBarTextColor);
    }
}

void Helper::installEventFilter(QApplication *app) const
{
    if (app) {
        app->installEventFilter(_eventFilter);
    }
}

void Helper::removeEventFilter(QApplication *app) const
{
    if (app) {
        app->removeEventFilter(_eventFilter);
    }
}

QColor transparentize(const QColor &color, qreal amount)
{
    auto clone = color;
    clone.setAlphaF(amount);
    return clone;
}

//____________________________________________________________________
QColor Helper::frameOutlineColor(const QPalette &palette, bool mouseOver, bool hasFocus, qreal opacity, AnimationMode mode) const
{
    QColor outline(KColorUtils::mix(palette.color(QPalette::Window), palette.color(QPalette::WindowText), frameIntensityBias()));

    // focus takes precedence over hover
    if (mode == AnimationFocus) {
        const QColor focus(focusColor(palette));
        const QColor hover(hoverColor(palette));

        if (mouseOver) {
            outline = KColorUtils::mix(hover, focus, opacity);
        } else {
            outline = KColorUtils::mix(outline, focus, opacity);
        }

    } else if (hasFocus) {
        outline = focusColor(palette);

    } else if (mode == AnimationHover) {
        const QColor hover(hoverColor(palette));
        outline = KColorUtils::mix(outline, hover, opacity);

    } else if (mouseOver) {
        outline = hoverColor(palette);
    }

    return outline;
}

//____________________________________________________________________
QColor Helper::hoverOutlineColor(const QPalette &palette) const
{
    return KColorUtils::mix(hoverColor(palette), palette.color(QPalette::WindowText), 0.15);
}

//____________________________________________________________________
QColor Helper::frameBackgroundColor(const QPalette &palette, QPalette::ColorGroup group) const
{
    return KColorUtils::mix(palette.color(group, QPalette::Window), palette.color(group, QPalette::Base), Metrics::Blend_Value);
}

//____________________________________________________________________
QColor Helper::arrowColor(const QPalette &palette, QPalette::ColorGroup group, QPalette::ColorRole role) const
{
    switch (role) {
    case QPalette::Text:
        return KColorUtils::mix(palette.color(group, QPalette::Text), palette.color(group, QPalette::Base), arrowShade);
    case QPalette::WindowText:
        return KColorUtils::mix(palette.color(group, QPalette::WindowText), palette.color(group, QPalette::Window), arrowShade);
    case QPalette::ButtonText:
        return KColorUtils::mix(palette.color(group, QPalette::ButtonText), palette.color(group, QPalette::Button), arrowShade);
    default:
        return palette.color(group, role);
    }
}

//____________________________________________________________________
QColor Helper::arrowColor(const QPalette &palette, bool mouseOver, bool hasFocus, qreal opacity, AnimationMode mode) const
{
    QColor outline(arrowColor(palette, QPalette::WindowText));
    if (mode == AnimationHover) {
        const QColor focus(focusColor(palette));
        const QColor hover(hoverColor(palette));
        if (hasFocus) {
            outline = KColorUtils::mix(focus, hover, opacity);
        } else {
            outline = KColorUtils::mix(outline, hover, opacity);
        }

    } else if (mouseOver) {
        outline = hoverColor(palette);

    } else if (mode == AnimationFocus) {
        const QColor focus(focusColor(palette));
        outline = KColorUtils::mix(outline, focus, opacity);

    } else if (hasFocus) {
        outline = focusColor(palette);
    }

    return outline;
}

//____________________________________________________________________
QColor Helper::scrollBarHandleColor(const QPalette &palette, bool mouseOver, bool hasFocus, qreal opacity, AnimationMode mode) const
{
    QColor color(alphaColor(palette.color(QPalette::WindowText), 0.5));

    // hover takes precedence over focus
    if (mode == AnimationHover) {
        const QColor hover(hoverColor(palette));
        const QColor focus(focusColor(palette));
        if (hasFocus) {
            color = KColorUtils::mix(focus, hover, opacity);
        } else {
            color = KColorUtils::mix(color, hover, opacity);
        }

    } else if (mouseOver) {
        color = hoverColor(palette);

    } else if (mode == AnimationFocus) {
        const QColor focus(focusColor(palette));
        color = KColorUtils::mix(color, focus, opacity);

    } else if (hasFocus) {
        color = focusColor(palette);
    }

    return color;
}

//______________________________________________________________________________
QColor Helper::checkBoxIndicatorColor(const QPalette &palette, bool mouseOver, bool active, qreal opacity, AnimationMode mode) const
{
    QColor color(KColorUtils::mix(palette.color(QPalette::Window), palette.color(QPalette::WindowText), 0.6));
    if (mode == AnimationHover) {
        const QColor focus(focusColor(palette));
        const QColor hover(hoverColor(palette));
        if (active) {
            color = KColorUtils::mix(focus, hover, opacity);
        } else {
            color = KColorUtils::mix(color, hover, opacity);
        }

    } else if (mouseOver) {
        color = hoverColor(palette);

    } else if (active) {
        color = focusColor(palette);
    }

    return color;
}

//______________________________________________________________________________
QColor Helper::separatorColor(const QPalette &palette) const
{
    return isDarkTheme(palette) ? QColor(255, 255, 255, 16) : QColor(0, 0, 0, 16);
}

//______________________________________________________________________________
QPalette Helper::disabledPalette(const QPalette &source, qreal ratio) const
{
    QPalette copy(source);

    const QList<QPalette::ColorRole> roles =
        {QPalette::Window, QPalette::Highlight, QPalette::WindowText, QPalette::ButtonText, QPalette::Text, QPalette::Button};
    for (const QPalette::ColorRole &role : roles) {
        copy.setColor(role, KColorUtils::mix(source.color(QPalette::Active, role), source.color(QPalette::Disabled, role), 1.0 - ratio));
    }

    return copy;
}

//____________________________________________________________________
QColor Helper::alphaColor(QColor color, qreal alpha) const
{
    if (alpha >= 0 && alpha < 1.0) {
        color.setAlphaF(alpha * color.alphaF());
    }
    return color;
}

//______________________________________________________________________________
void Helper::renderDebugFrame(QPainter *painter, const QRectF &rect) const
{
    painter->save();
    painter->setRenderHints(QPainter::Antialiasing);
    painter->setBrush(Qt::NoBrush);
    painter->setPen(Qt::red);
    painter->drawRect(strokedRect(rect));
    painter->restore();
}

//______________________________________________________________________________
void Helper::renderFocusLine(QPainter *painter, const QRectF &rect, const QColor &color) const
{
    if (!color.isValid()) {
        return;
    }

    painter->save();
    painter->setRenderHint(QPainter::Antialiasing, false);
    painter->setBrush(Qt::NoBrush);
    painter->setPen(color);

    painter->translate(0, 1); // two pixels below the text
    painter->drawLine(rect.bottomLeft(), rect.bottomRight());
    painter->restore();
}

//______________________________________________________________________________
void Helper::renderFrame(QPainter *painter, const QRectF &rect, const QColor &color, bool enabled) const
{
    const qreal radius = frameRadius(PenWidth::NoPen, -1);

    painter->setRenderHint(QPainter::Antialiasing);
    if (enabled) {
        renderRoundedRectShadow(painter, rect, 5, radius);
    } else {
        renderOutline(painter, rect, radius, 10);
    }

    painter->setPen(Qt::NoPen);
    painter->setBrush(color);
    painter->drawRoundedRect(rect.adjusted(-1, -1, 1, 1), radius, radius);
}

//______________________________________________________________________________
void Helper::renderSidePanelFrame(QPainter *painter, const QRectF &rect, const QColor &outline, Side side) const
{
    // check color
    if (!outline.isValid()) {
        return;
    }

    // adjust rect
    QRectF frameRect(strokedRect(rect));

    // setup painter
    painter->setRenderHint(QPainter::Antialiasing);
    painter->setPen(outline);

    // render
    switch (side) {
    default:
    case SideLeft:
        painter->drawLine(frameRect.topRight(), frameRect.bottomRight());
        break;

    case SideTop:
        painter->drawLine(frameRect.topLeft(), frameRect.topRight());
        break;

    case SideRight:
        painter->drawLine(frameRect.topLeft(), frameRect.bottomLeft());
        break;

    case SideBottom:
        painter->drawLine(frameRect.bottomLeft(), frameRect.bottomRight());
        break;

    case AllSides: {
        const qreal radius(frameRadius(PenWidth::Frame));
        painter->drawRoundedRect(frameRect, radius, radius);
        break;
    }
    }
}

//______________________________________________________________________________
void Helper::renderMenuFrame(QPainter *painter, const QRectF &rect, const QColor &color, const QColor &outline, bool roundCorners, Qt::Edges seamlessEdges)
    const
{
    painter->save();

    // set brush
    if (color.isValid()) {
        painter->setBrush(color);
    } else {
        painter->setBrush(Qt::NoBrush);
    }

    // We simulate being able to independently adjust corner radii by
    // setting a clip region and then extending the rectangle beyond it.
    if (seamlessEdges != Qt::Edges()) {
        painter->setClipRect(rect);
    }

    if (roundCorners) {
        painter->setRenderHint(QPainter::Antialiasing);
        QRectF frameRect(rect);

        qreal radius(Metrics::Frame_FrameRadius);

        frameRect.adjust( //
            seamlessEdges.testFlag(Qt::LeftEdge) ? -radius : 0,
            seamlessEdges.testFlag(Qt::TopEdge) ? -radius : 0,
            seamlessEdges.testFlag(Qt::RightEdge) ? radius : 0,
            seamlessEdges.testFlag(Qt::BottomEdge) ? radius : 0);

        painter->setPen(Qt::NoPen);
        painter->drawRoundedRect(frameRect, radius, radius);

        // the outline can be translucent, so it goes over the fill
        if (outline.isValid()) {
            painter->setCompositionMode(QPainter::CompositionMode_SourceOver);
            painter->setPen(outline);
            painter->setBrush(Qt::NoBrush);
            radius = frameRadiusForNewPenWidth(radius, PenWidth::Frame);
            painter->drawRoundedRect(strokedRect(frameRect), radius, radius);
        }

    } else {
        painter->setRenderHint(QPainter::Antialiasing, false);
        QRectF frameRect(rect);

        frameRect.adjust( //
            seamlessEdges.testFlag(Qt::LeftEdge) ? 1 : 0,
            seamlessEdges.testFlag(Qt::TopEdge) ? 1 : 0,
            seamlessEdges.testFlag(Qt::RightEdge) ? -1 : 0,
            seamlessEdges.testFlag(Qt::BottomEdge) ? -1 : 0);

        if (outline.isValid()) {
            painter->setPen(outline);
            frameRect.adjust(0, 0, -1, -1);

        } else {
            painter->setPen(Qt::NoPen);
        }

        painter->drawRect(frameRect);
    }

    painter->restore();
}

QRegion Helper::menuFrameRegion(const QMenu *widget)
{
    if (!widget) {
        return {};
    }

    const bool hasAlpha(hasAlphaChannel(widget));
    const auto seamlessEdges = menuSeamlessEdges(widget);
    const auto roundCorners = hasAlpha;

    if (roundCorners) {
        QRectF frameRect(widget->rect());

        qreal radius(Metrics::Frame_FrameRadius);

        frameRect.adjust( //
            seamlessEdges.testFlag(Qt::LeftEdge) ? -radius : 0,
            seamlessEdges.testFlag(Qt::TopEdge) ? -radius : 0,
            seamlessEdges.testFlag(Qt::RightEdge) ? radius : 0,
            seamlessEdges.testFlag(Qt::BottomEdge) ? radius : 0);

        // outline is always valid/drawn
        frameRect = strokedRect(frameRect);
        radius = frameRadiusForNewPenWidth(radius, PenWidth::Frame);

        QPainterPath path;
        path.addRoundedRect(frameRect, radius, radius);
        return QRegion(path.toFillPolygon().toPolygon()).intersected(widget->rect());
    }

    return QRegion(widget->rect());
}

//______________________________________________________________________________
void Helper::renderButtonFrame(QPainter *painter,
                               const QRectF &rect,
                               const QPalette &palette,
                               const QHash<QByteArray, bool> &stateProperties,
                               qreal penAnimation) const
{
    // Flexoki-Rams: Darkly's buttons (its renderButtonFrame, renderToolButtonFrame and their colors). States change the fill, not an outline.
    const bool enabled = stateProperties.value("enabled", true);
    // the text on it is HighlightedText, so both follow a palette set by the application; disabled palettes have no accent
    const QColor accent = enabled ? palette.color(QPalette::Highlight) : focusColor(palette);
    const bool hasFocus = enabled && stateProperties.value("visualFocus");
    const bool mouseOver = enabled && stateProperties.value("hovered");
    const bool sunken = stateProperties.value("down") || stateProperties.value("checked");
    const bool flat = stateProperties.value("flat");
    const bool roundButton = stateProperties.value("roundButton");
    const qreal roundRadius = std::min(rect.width(), rect.height()) / 2;

    painter->setRenderHint(QPainter::Antialiasing, true);
    painter->setPen(Qt::NoPen);

    QRectF frameRect;
    qreal radius;
    if (flat) {
        const QColor text = palette.color(QPalette::WindowText);
        QColor color;
        if (penAnimation != AnimationData::OpacityInvalid && !hasFocus && !sunken) {
            color = alphaColor(text, 0.1 * penAnimation);
        } else if (mouseOver) {
            color = alphaColor(text, 0.1);
        } else if (hasFocus) {
            color = accent;
        } else if (sunken) {
            color = alphaColor(text, 0.2);
        }

        frameRect = rect.adjusted(1, 1, -1, -1);
        radius = roundButton ? roundRadius : frameRadius(sunken ? PenWidth::NoPen : PenWidth::Frame);
        if (color.isValid()) {
            painter->setBrush(color);
            painter->drawRoundedRect(frameRect, radius, radius);
        }

    } else {
        // the edge of the widget is for the shadow
        frameRect = rect.adjusted(Metrics::Frame_FrameWidth, Metrics::Frame_FrameWidth, -Metrics::Frame_FrameWidth, -Metrics::Frame_FrameWidth);
        radius = roundButton ? roundRadius : frameRadius() - Metrics::Frame_FrameWidth;

        QColor color = palette.color(QPalette::Button);
        if (enabled && stateProperties.value("defaultButton")) {
            color = KColorUtils::mix(color, palette.color(QPalette::Base), 0.7);
        }

        if (sunken) {
            frameRect.translate(0, 1);
            color = accent.darker(110);
            renderRoundedRectShadow(painter, frameRect, 2, radius);
        } else {
            if (hasFocus) {
                color = mouseOver ? accent.lighter(115).lighter(102) : accent;
            } else if (mouseOver) {
                color = color.lighter(105);
            }
            if (enabled) {
                renderRoundedRectShadow(painter, frameRect, mouseOver || hasFocus ? 6 : 3, radius);
            }
        }

        painter->setPen(Qt::NoPen);
        painter->setBrush(color);
        painter->drawRoundedRect(frameRect, radius, radius);

        if (enabled && isDarkTheme(palette)) {
            renderTopHighlight(painter, frameRect, radius);
        }

        if (sunken && mouseOver) {
            painter->setBrush(alphaColor(accent.darker(200), 0.5));
            painter->drawRoundedRect(frameRect, radius, radius);
        }
    }

    // KDE marks changed settings this way
    if (stateProperties.value("hasNeutralHighlight")) {
        painter->setPen(QPen(neutralText(palette), PenWidth::Frame));
        painter->setBrush(Qt::NoBrush);
        painter->drawRoundedRect(strokedRect(frameRect), radius, radius);
    }
}

//______________________________________________________________________________
void Helper::renderLineEdit(QPainter *painter, const QRectF &rect, const QColor &color, const QColor &outline, bool enabled, qreal focus) const
{
    painter->setRenderHint(QPainter::Antialiasing);

    const QRectF baseRect = rect.adjusted(Metrics::Frame_FrameWidth, Metrics::Frame_FrameWidth, -Metrics::Frame_FrameWidth, -Metrics::Frame_FrameWidth);
    const qreal baseRadius = frameRadius(PenWidth::NoPen, -1);

    // the field shrinks by one pixel to make room for the ring
    const qreal shrink = focus > 0 ? 1 : 0;

    if (enabled) {
        const qreal opacity = painter->opacity();
        if (focus < 1) {
            painter->setOpacity(opacity * (1 - focus));
            renderRoundedRectShadow(painter, baseRect, 5, baseRadius);
        }
        if (focus > 0) {
            painter->setOpacity(opacity * focus);
            renderRoundedRectShadow(painter, baseRect.adjusted(1, 1, -1, -1), 7, baseRadius);
            painter->setPen(Qt::NoPen);
            painter->setBrush(alphaColor(outline, 0.6));
            painter->drawRoundedRect(baseRect.adjusted(-1, -1, 1, 1), baseRadius + 1, baseRadius + 1);
        }
        painter->setOpacity(opacity);
    }

    painter->setPen(Qt::NoPen);
    painter->setBrush(color);
    painter->drawRoundedRect(baseRect.adjusted(shrink, shrink, -shrink, -shrink), baseRadius - shrink, baseRadius - shrink);
}

//______________________________________________________________________________
void Helper::renderGroupBox(QPainter *painter, const QRectF &rect, const QColor &color) const
{
    painter->setRenderHint(QPainter::Antialiasing);
    const QRectF frameRect = rect.adjusted(Metrics::Frame_FrameWidth, Metrics::Frame_FrameWidth, -Metrics::Frame_FrameWidth, -Metrics::Frame_FrameWidth);
    const qreal radius = frameRadius(PenWidth::NoPen, -1);

    renderRoundedRectShadow(painter, frameRect, 4, radius);
    renderOutline(painter, frameRect, radius, 6);
    painter->setPen(Qt::NoPen);
    painter->setBrush(color);
    painter->drawRoundedRect(frameRect, radius, radius);
}

//______________________________________________________________________________
void Helper::renderToolBoxFrame(QPainter *painter, const QRectF &rect, int tabWidth, const QColor &outline) const
{
    if (!outline.isValid()) {
        return;
    }

    // round radius
    const qreal radius(frameRadius(PenWidth::Frame));
    const QSizeF cornerSize(2 * radius, 2 * radius);

    // if rect - tabwidth is even, need to increase tabWidth by 1 unit
    // for anti aliasing
    if (!((rect.toRect().width() - tabWidth) % 2)) {
        ++tabWidth;
    }

    // adjust rect for antialiasing
    QRectF baseRect(strokedRect(rect));

    // create path
    QPainterPath path;
    path.moveTo(0, baseRect.height() - 1);
    path.lineTo((baseRect.width() - tabWidth) / 2 - radius, baseRect.height() - 1);
    path.arcTo(QRectF(QPointF((baseRect.width() - tabWidth) / 2 - 2 * radius, baseRect.height() - 1 - 2 * radius), cornerSize), 270, 90);
    path.lineTo((baseRect.width() - tabWidth) / 2, radius);
    path.arcTo(QRectF(QPointF((baseRect.width() - tabWidth) / 2, 0), cornerSize), 180, -90);
    path.lineTo((baseRect.width() + tabWidth) / 2 - 1 - radius, 0);
    path.arcTo(QRectF(QPointF((baseRect.width() + tabWidth) / 2 - 1 - 2 * radius, 0), cornerSize), 90, -90);
    path.lineTo((baseRect.width() + tabWidth) / 2 - 1, baseRect.height() - 1 - radius);
    path.arcTo(QRectF(QPointF((baseRect.width() + tabWidth) / 2 - 1, baseRect.height() - 1 - 2 * radius), cornerSize), 180, 90);
    path.lineTo(baseRect.width() - 1, baseRect.height() - 1);

    // render
    painter->setRenderHints(QPainter::Antialiasing);
    painter->setBrush(Qt::NoBrush);
    painter->setPen(outline);
    painter->translate(baseRect.topLeft());
    painter->drawPath(path);
}

//______________________________________________________________________________
void Helper::renderTabWidgetFrame(QPainter *painter, const QRectF &rect, const QColor &color) const
{
    const QRectF frameRect = rect.adjusted(Metrics::Frame_FrameWidth, Metrics::Frame_FrameWidth, -Metrics::Frame_FrameWidth, -Metrics::Frame_FrameWidth);
    const qreal radius = frameRadius(PenWidth::NoPen, -1);

    painter->setRenderHint(QPainter::Antialiasing);
    renderRoundedRectShadow(painter, frameRect, 5, radius);
    painter->setPen(Qt::NoPen);
    painter->setBrush(color);
    painter->drawRoundedRect(frameRect, radius, radius);
}

//______________________________________________________________________________
void Helper::renderSeparator(QPainter *painter, const QRectF &rect, const QColor &color, bool vertical) const
{
    painter->setRenderHint(QPainter::Antialiasing, false);
    painter->setBrush(Qt::NoBrush);
    painter->setPen(color);

    if (vertical) {
        painter->translate(rect.width() / 2, 0);
        painter->drawLine(rect.topLeft(), rect.bottomLeft());

    } else {
        painter->translate(0, rect.height() / 2);
        painter->drawLine(rect.topLeft(), rect.topRight());
    }
}

//______________________________________________________________________________
void Helper::renderCheckBoxBackground(QPainter *painter,
                                      const QRectF &rect,
                                      const QPalette &palette,
                                      CheckBoxState state,
                                      bool neutalHighlight,
                                      bool sunken,
                                      bool mouseOver,
                                      qreal animation) const
{
    painter->setRenderHint(QPainter::Antialiasing, true);

    const bool dark = isDarkTheme(palette);
    const bool filled = state == CheckOn;
    const QRectF frameRect = rect.adjusted(1, 1, -1, -1);
    const qreal radius = Metrics::CheckBox_Radius;
    const auto hovered = [mouseOver](const QColor &color) {
        return mouseOver ? color.lighter(110) : color;
    };

    renderRoundedRectShadow(painter, frameRect, state == CheckOff ? 2 : 4, radius);
    if (state == CheckOff ? !mouseOver || sunken : !dark) {
        renderOutline(painter, frameRect, radius, 4);
    }

    painter->setPen(Qt::NoPen);
    painter->setBrush(hovered(palette.color(filled ? QPalette::Highlight : QPalette::Button)));
    painter->drawRoundedRect(frameRect, radius, radius);
    if (state == CheckAnimated) {
        painter->setBrush(alphaColor(hovered(palette.color(QPalette::Highlight)), animation));
        painter->drawRoundedRect(frameRect, radius, radius);
    }

    if (dark) {
        renderTopHighlight(painter, frameRect, radius);
    }

    if (neutalHighlight) {
        painter->setPen(QPen(neutralText(palette), PenWidth::Frame));
        painter->setBrush(Qt::NoBrush);
        painter->drawRoundedRect(strokedRect(frameRect), radius, radius);
    }
}

//______________________________________________________________________________
void Helper::renderCheckBox(QPainter *painter, const QRectF &rect, const QPalette &palette, CheckBoxState state, CheckBoxState target, qreal animation) const
{
    painter->setRenderHint(QPainter::Antialiasing, true);

    const QPointF origin = rect.topLeft() + QPointF(1, 1);
    const qreal progress = state == CheckAnimated ? animation : 1;

    if (target == CheckOn) {
        QPainterPath path(origin + QPointF(5, 8.5));
        path.lineTo(origin + QPointF(7, 11));
        path.lineTo(origin + QPointF(12, 5));

        // the mark is drawn along its length, over a shadow one pixel below
        QPen pen(QColor(0, 0, 0, 100), 2, Qt::SolidLine, Qt::RoundCap, Qt::RoundJoin);
        if (state == CheckAnimated) {
            pen.setCapStyle(Qt::FlatCap);
            pen.setDashPattern({path.length() / 2 * progress, path.length()});
        }
        painter->setBrush(Qt::NoBrush);
        painter->setPen(pen);
        painter->drawPath(path.translated(0, 1));
        pen.setColor(palette.color(QPalette::HighlightedText));
        painter->setPen(pen);
        painter->drawPath(path);

    } else if (target == CheckPartial) {
        // Darkly's dots have the color of highlighted text, which nearly disappears here: there is no highlight below them
        painter->setPen(Qt::NoPen);
        painter->setBrush(palette.color(QPalette::ButtonText));
        for (int i = 0; i < qRound(3 * progress); ++i) {
            painter->drawEllipse(QRectF(origin + QPointF(3 + 4 * i, 7), QSizeF(2, 2)));
        }
    }
}

//______________________________________________________________________________
void Helper::renderRadioButtonBackground(QPainter *painter,
                                         const QRectF &rect,
                                         const QPalette &palette,
                                         RadioButtonState state,
                                         bool neutalHighlight,
                                         bool sunken,
                                         bool mouseOver,
                                         qreal animation) const
{
    painter->setRenderHint(QPainter::Antialiasing, true);

    const bool dark = isDarkTheme(palette);
    const QRectF frameRect = rect.adjusted(1, 1, -1, -1);
    const qreal radius = frameRect.width() / 2;

    renderRoundedRectShadow(painter, frameRect, state == RadioOff ? 2 : 4, radius);
    if (state == RadioOff ? !mouseOver || sunken : !dark) {
        renderOutline(painter, frameRect, radius, 4);
    }

    const qreal on = state == RadioOff ? 0 : state == RadioOn ? 1 : qBound(0.0, animation, 1.0);
    const QColor color = KColorUtils::mix(palette.color(QPalette::Button), palette.color(QPalette::Highlight), on);
    painter->setPen(Qt::NoPen);
    painter->setBrush(mouseOver ? color.lighter(110) : color);
    painter->drawEllipse(frameRect);

    if (dark) {
        renderTopHighlight(painter, frameRect, radius);
    }

    if (neutalHighlight) {
        painter->setPen(QPen(neutralText(palette), PenWidth::Frame));
        painter->setBrush(Qt::NoBrush);
        painter->drawEllipse(strokedRect(frameRect));
    }
}

//______________________________________________________________________________
void Helper::renderRadioButton(QPainter *painter, const QRectF &rect, const QPalette &palette, RadioButtonState state, qreal animation) const
{
    if (state == RadioOff) {
        return;
    }

    painter->setRenderHint(QPainter::Antialiasing, true);
    const qreal radius = (rect.width() / 2 - 5) * (state == RadioAnimated ? animation : 1);
    const QRectF markerRect(rect.center() - QPointF(radius, radius), QSizeF(2 * radius, 2 * radius));

    renderOutline(painter, markerRect, radius, 35);
    painter->setPen(Qt::NoPen);
    painter->setBrush(palette.color(QPalette::HighlightedText));
    painter->drawEllipse(markerRect);
}

//______________________________________________________________________________
void Helper::renderSliderGroove(QPainter *painter, const QRectF &rect, const QColor &color) const
{
    if (!color.isValid()) {
        return;
    }

    painter->setRenderHint(QPainter::Antialiasing, true);
    painter->setPen(Qt::NoPen);
    if (color.alpha() == 255) {
        // the filled part has a slight gradient around its hue
        QLinearGradient gradient(rect.topLeft(), rect.bottomRight());
        QColor c = color;
        c.setHsv(qMax(0, color.hue() - 5), color.saturation(), color.value());
        gradient.setColorAt(0, c);
        c.setHsv(color.hue() + 5, color.saturation(), color.value());
        gradient.setColorAt(1, c);
        painter->setBrush(gradient);
    } else {
        painter->setBrush(color);
    }
    painter->drawRoundedRect(rect, 0.5 * Metrics::Slider_GrooveThickness, 0.5 * Metrics::Slider_GrooveThickness);
}

//______________________________________________________________________________
void Helper::renderDialGroove(QPainter *painter, const QRectF &rect, const QColor &color, qreal penWidth, qreal first, qreal last) const
{
    const int angleStart(first * 180 * 16 / M_PI);
    const int angleSpan((last - first) * 180 * 16 / M_PI);
    if (!color.isValid() || angleSpan == 0) {
        return;
    }

    painter->setRenderHint(QPainter::Antialiasing, true);
    painter->setPen(QPen(color, penWidth, Qt::SolidLine, Qt::RoundCap));
    painter->setBrush(Qt::NoBrush);
    painter->drawArc(rect.adjusted(penWidth / 2, penWidth / 2, -penWidth / 2, -penWidth / 2), angleStart, angleSpan);
}

//______________________________________________________________________________
void Helper::renderSliderHandle(QPainter *painter, const QRectF &rect, const QColor &color, bool sunken) const
{
    painter->setRenderHint(QPainter::Antialiasing, true);
    const QRectF frameRect = rect.adjusted(3, 3, -3, -3);

    if (!sunken) {
        renderEllipseShadow(painter, frameRect);
    }

    painter->setPen(Qt::NoPen);
    painter->setBrush(color);
    painter->drawEllipse(frameRect);
    renderTopHighlight(painter, frameRect, frameRect.width() / 2);
}

//______________________________________________________________________________
void Helper::renderProgressBarGroove(QPainter *painter, const QRectF &rect, const QColor &color) const
{
    if (!color.isValid()) {
        return;
    }

    painter->setRenderHint(QPainter::Antialiasing, true);
    painter->setPen(Qt::NoPen);
    painter->setBrush(color);
    painter->drawRoundedRect(rect, 0.5 * Metrics::ProgressBar_Thickness, 0.5 * Metrics::ProgressBar_Thickness);
}

//______________________________________________________________________________
void Helper::renderProgressBarBusyContents(QPainter *painter,
                                           const QRectF &rect,
                                           const QColor &first,
                                           const QColor &second,
                                           bool horizontal,
                                           bool reverse,
                                           int progress) const
{
    // setup painter
    painter->setRenderHint(QPainter::Antialiasing, true);

    const QRectF baseRect(rect);
    const qreal radius(0.5 * Metrics::ProgressBar_Thickness);

    // setup brush
    QPixmap pixmap(horizontal ? 2 * Metrics::ProgressBar_BusyIndicatorSize : 1, horizontal ? 1 : 2 * Metrics::ProgressBar_BusyIndicatorSize);
    pixmap.fill(second);
    if (horizontal) {
        QPainter painter(&pixmap);
        painter.setBrush(first);
        painter.setPen(Qt::NoPen);

        progress %= 2 * Metrics::ProgressBar_BusyIndicatorSize;
        if (reverse) {
            progress = 2 * Metrics::ProgressBar_BusyIndicatorSize - progress - 1;
        }
        painter.drawRect(QRect(0, 0, Metrics::ProgressBar_BusyIndicatorSize, 1).translated(progress, 0));

        if (progress > Metrics::ProgressBar_BusyIndicatorSize) {
            painter.drawRect(QRect(0, 0, Metrics::ProgressBar_BusyIndicatorSize, 1).translated(progress - 2 * Metrics::ProgressBar_BusyIndicatorSize, 0));
        }

    } else {
        QPainter painter(&pixmap);
        painter.setBrush(first);
        painter.setPen(Qt::NoPen);

        progress %= 2 * Metrics::ProgressBar_BusyIndicatorSize;
        progress = 2 * Metrics::ProgressBar_BusyIndicatorSize - progress - 1;
        painter.drawRect(QRect(0, 0, 1, Metrics::ProgressBar_BusyIndicatorSize).translated(0, progress));

        if (progress > Metrics::ProgressBar_BusyIndicatorSize) {
            painter.drawRect(QRect(0, 0, 1, Metrics::ProgressBar_BusyIndicatorSize).translated(0, progress - 2 * Metrics::ProgressBar_BusyIndicatorSize));
        }
    }

    painter->setPen(Qt::NoPen);
    painter->setBrush(pixmap);
    painter->drawRoundedRect(baseRect, radius, radius);
}

//______________________________________________________________________________
void Helper::renderScrollBarHandle(QPainter *painter, const QRectF &rect, const QColor &fg) const
{
    // setup painter
    painter->setRenderHint(QPainter::Antialiasing, true);

    const QRectF baseRect(rect);
    const qreal radius(0.5 * std::min({baseRect.width(), baseRect.height(), (qreal)Metrics::ScrollBar_SliderWidth}));

    // Flexoki-Rams: a flat pill in the handle color, no outline, like Darkly's (Breeze outlines it over a dimmer fill).
    painter->setPen(Qt::NoPen);
    painter->setBrush(fg);
    painter->drawRoundedRect(baseRect, radius, radius);
}

//______________________________________________________________________________
void Helper::renderTabBarTab(QPainter *painter,
                             const QRectF &rect,
                             const QPalette &palette,
                             const QHash<QByteArray, bool> &stateProperties,
                             Corners corners,
                             qreal animation) const
{
    painter->setRenderHint(QPainter::Antialiasing, true);
    painter->setPen(Qt::NoPen);

    // the part of the strip under this tab
    // (on the light scheme Darkly's shadow color comes out yellow, like a warning: a neutral tint is used there)
    painter->setBrush(isDarkTheme(palette) ? alphaColor(palette.color(QPalette::Shadow), 0.4) : separatorColor(palette));
    painter->drawPath(roundedPath(rect, corners, frameRadius(PenWidth::NoPen, -1)));

    const QRectF tabRect = rect.adjusted(Metrics::TabBar_TabInset, Metrics::TabBar_TabInset, -Metrics::TabBar_TabInset, -Metrics::TabBar_TabInset);
    qreal radius = frameRadius();

    if (stateProperties.value("selected")) {
        if (stateProperties.value("raised")) {
            painter->save();
            painter->setClipRect(rect, Qt::IntersectClip); // the shadow must not reach the next tab
            renderRoundedRectShadow(painter, tabRect, 6, radius);
            painter->restore();
        } else {
            radius = frameRadius(PenWidth::NoPen, -1);
        }
        painter->setBrush(stateProperties.value("onFrame") ? frameBackgroundColor(palette) : palette.color(QPalette::Window));
        painter->drawRoundedRect(tabRect, radius, radius);

    } else if (stateProperties.value("enabled") && (stateProperties.value("hovered") || animation != AnimationData::OpacityInvalid)) {
        painter->setBrush(alphaColor(hoverColor(palette), animation != AnimationData::OpacityInvalid ? 0.2 * animation : 0.2));
        painter->drawRoundedRect(tabRect, radius, radius);
    }
}

//______________________________________________________________________________
void Helper::renderArrow(QPainter *painter, const QRectF &rect, const QColor &color, ArrowOrientation orientation) const
{
    int size = std::min({rect.toRect().width(), rect.toRect().height(), Metrics::ArrowSize});
    // No point in trying to draw if it's too small
    if (size <= 0) {
        return;
    }

    qreal penOffset = PenWidth::Symbol / 2.0;
    qreal center = size / 2.0;
    qreal maxExtent = size * 0.75;
    qreal minExtent = size / 4.0;
    qreal sizeOffset = 0;
    int remainder = size % 4;
    if (remainder == 2) {
        sizeOffset = 0.5;
    } else if (remainder == 1) {
        sizeOffset = -0.25;
    } else if (remainder == 3) {
        sizeOffset = 0.25;
    }

    QPolygonF arrow;
    switch (orientation) {
    case ArrowUp:
        arrow = QVector<QPointF>{
            {penOffset, maxExtent - penOffset - sizeOffset}, // left
            {center, minExtent - sizeOffset}, // mid
            {size - penOffset, maxExtent - penOffset - sizeOffset} // right
        };
        break;
    case ArrowDown:
        arrow = QVector<QPointF>{
            {penOffset, minExtent + penOffset + sizeOffset}, // left
            {center, maxExtent + sizeOffset}, // mid
            {size - penOffset, minExtent + penOffset + sizeOffset} // right
        };
        break;
    case ArrowLeft:
        arrow = QVector<QPointF>{
            {maxExtent - penOffset - sizeOffset, penOffset}, // top
            {minExtent - sizeOffset, center}, // mid
            {maxExtent - penOffset - sizeOffset, size - penOffset}, // bottom
        };
        break;
    case ArrowRight:
        arrow = QVector<QPointF>{
            {minExtent + penOffset + sizeOffset, penOffset}, // top
            {maxExtent + sizeOffset, center}, // mid
            {minExtent + penOffset + sizeOffset, size - penOffset}, // bottom
        };
        break;
    default:
        break;
    }

    arrow.translate(rect.x() + (rect.width() - size) / 2.0, rect.y() + (rect.height() - size) / 2.0);

    painter->save();
    painter->setRenderHints(QPainter::Antialiasing);
    painter->setBrush(Qt::NoBrush);
    QPen pen(color, PenWidth::Symbol);
    pen.setCapStyle(Qt::SquareCap);
    pen.setJoinStyle(Qt::MiterJoin);
    painter->setPen(pen);
    painter->drawPolyline(arrow);
    painter->restore();
}

//______________________________________________________________________________
void Helper::renderDecorationButton(QPainter *painter, const QRectF &rect, const QColor &color, ButtonType buttonType, bool inverted) const
{
    painter->save();
    painter->setViewport(rect.toRect());
    painter->setWindow(0, 0, 18, 18);
    painter->setRenderHints(QPainter::Antialiasing);

    // initialize pen
    QPen pen;
    pen.setCapStyle(Qt::RoundCap);
    pen.setJoinStyle(Qt::MiterJoin);

    if (inverted) {
        // render circle
        painter->setPen(Qt::NoPen);
        painter->setBrush(color);
        painter->drawEllipse(QRectF(0, 0, 18, 18));

        // take out the inner part
        painter->setCompositionMode(QPainter::CompositionMode_DestinationOut);
        painter->setBrush(Qt::NoBrush);
        pen.setColor(Qt::black);

    } else {
        painter->setBrush(Qt::NoBrush);
        pen.setColor(color);
    }

    pen.setCapStyle(Qt::RoundCap);
    pen.setJoinStyle(Qt::MiterJoin);
    pen.setWidthF(PenWidth::Symbol * qMax(1.0, 18.0 / rect.width()));
    painter->setPen(pen);

    switch (buttonType) {
    case ButtonClose: {
        painter->drawLine(QPointF(5, 5), QPointF(13, 13));
        painter->drawLine(13, 5, 5, 13);
        break;
    }

    case ButtonMaximize: {
        painter->drawPolyline(QVector<QPointF>{QPointF(4, 11), QPointF(9, 6), QPointF(14, 11)});
        break;
    }

    case ButtonMinimize: {
        painter->drawPolyline(QVector<QPointF>{QPointF(4, 7), QPointF(9, 12), QPointF(14, 7)});
        break;
    }

    case ButtonRestore: {
        pen.setJoinStyle(Qt::RoundJoin);
        painter->setPen(pen);
        painter->drawPolygon(QVector<QPointF>{QPointF(4.5, 9), QPointF(9, 4.5), QPointF(13.5, 9), QPointF(9, 13.5)});
        break;
    }

    default:
        break;
    }

    painter->restore();
}

//______________________________________________________________________________
void Helper::renderRoundedRectShadow(QPainter *painter, const QRectF &rect, int blurRadius, qreal cornerRadius) const
{
    // One small blurred box per blur, radius and scale, whose middle is stretched to the size of the control.
    // It is drawn in device pixels: on a scaled screen its nine tiles would otherwise leave gaps between them.
    const QTransform toDevice = painter->deviceTransform();
    // Everything below is computed from the rounded values the key holds, so that equal keys mean equal boxes.
    const int scaleKey = qRound(std::sqrt(qAbs(toDevice.determinant())) * 1024);
    const int cornerKey = qRound(cornerRadius * 1024);
    if (scaleKey == 0 || rect.isEmpty()) {
        return;
    }
    const qreal scale = scaleKey / 1024.0;
    cornerRadius = cornerKey / 1024.0;
    const quint64 key = quint64(blurRadius) << 48 | quint64(cornerKey) << 24 | quint64(scaleKey);

    // Measured on screen: this blur is wider than Darkly's (QGraphicsBlurEffect) for the same number
    const int radius = qMax(2, qRound(0.65 * blurRadius * scale));
    const int extent = (BoxShadowRenderer::calculateMinimumBoxSize(radius).width() - 1) / 2;

    const int size = 2 * qCeil((cornerRadius + 2 * blurRadius) * scale) + 1;
    const int side = size + 2 * extent;
    const int corner = (side - 1) / 2;

    QPixmap *pixmap = _shadows.object(key);
    if (!pixmap) {
        BoxShadowRenderer renderer;
        renderer.setBoxSize(QSizeF(size, size));
        renderer.setBorderRadius(cornerRadius * scale * size / 2); // it divides this by half of the size
        renderer.addShadow(QPointF(0.5, 0.5), radius, QColor(0, 0, 0, 40)); // it centers odd sizes half a pixel off

        pixmap = new QPixmap(QPixmap::fromImage(renderer.render().copy(0, 0, side, side)));
        _shadows.insert(key, pixmap);
    }

    // one pixel below the control
    const QRectF target = toDevice.mapRect(rect.translated(0, 1));
    const int x = qRound(target.left()) - extent;
    const int y = qRound(target.top()) - extent;
    const int width = qRound(target.right()) + extent - x;
    const int height = qRound(target.bottom()) + extent - y;

    // The corners as they are, the pixel between them stretched, and nothing in the middle, which the control covers.
    // Not a TileSet: it stretches with smoothing, which looks the same here and takes most of the time of a button.
    const int w = qMin(corner, width / 2);
    const int h = qMin(corner, height / 2);
    const struct {
        int from, to, length, stretched;
    } columns[] = {{0, x, w, w}, {corner, x + w, 1, width - 2 * w}, {side - w, x + width - w, w, w}},
      rows[] = {{0, y, h, h}, {corner, y + h, 1, height - 2 * h}, {side - h, y + height - h, h, h}};

    const QTransform transform = painter->transform();
    const bool smooth = painter->testRenderHint(QPainter::SmoothPixmapTransform);
    painter->setTransform(toDevice.inverted(), true);
    painter->setRenderHint(QPainter::SmoothPixmapTransform, false);
    for (const auto &column : columns) {
        for (const auto &row : rows) {
            if (column.stretched > 0 && row.stretched > 0 && (&column != &columns[1] || &row != &rows[1])) {
                painter->drawPixmap(column.to, row.to, column.stretched, row.stretched, *pixmap, column.from, row.from, column.length, row.length);
            }
        }
    }
    painter->setRenderHint(QPainter::SmoothPixmapTransform, smooth);
    painter->setTransform(transform);
}

//______________________________________________________________________________
void Helper::renderOutline(QPainter *painter, const QRectF &rect, qreal radius, int strength) const
{
    painter->setPen(QPen(QColor(0, 0, 0, strength), PenWidth::Frame));
    painter->setBrush(Qt::NoBrush);
    painter->drawRoundedRect(rect.adjusted(-0.5, -0.5, 0.5, 0.5), radius, radius);
}

//______________________________________________________________________________
void Helper::renderTopHighlight(QPainter *painter, const QRectF &rect, qreal radius) const
{
    if (rect.isEmpty()) {
        return;
    }

    // what is left of the shape when the same shape, one pixel lower, is taken out
    const quint64 key = quint64(qRound(rect.width() * 4)) << 40 | quint64(qRound(rect.height() * 4)) << 16 | quint64(qRound(radius * 4));
    QPainterPath *path = _highlights.object(key);
    if (!path) {
        QPainterPath shape;
        shape.addRoundedRect(QRectF(QPointF(0, 0), rect.size()), radius, radius);
        path = new QPainterPath(shape.subtracted(shape.translated(0, 1)));
        _highlights.insert(key, path);
    }

    painter->setPen(Qt::NoPen);
    painter->setBrush(QColor(255, 255, 255, 30));
    painter->drawPath(path->translated(rect.topLeft()));
}

//______________________________________________________________________________
void Helper::renderEllipseShadow(QPainter *painter, const QRectF &rect) const
{
    painter->setPen(Qt::NoPen);
    painter->setBrush(QColor(0, 0, 0, 20));
    painter->drawEllipse(rect.adjusted(-1, -1, 1, 1));

    // rings that get darker towards the handle, one pixel lower
    qreal alpha = 1;
    for (int size = 5; size >= 0; --size) {
        painter->setBrush(QColor(0, 0, 0, int(alpha)));
        painter->drawEllipse(rect.adjusted(-size, 1 - size, size, 1 + size));
        alpha += 2 + alpha / 5;
    }
}

void Helper::renderSelection(QPainter *painter, const QRectF &rect, const QBrush &brush, Corners corners) const
{
    painter->setRenderHint(QPainter::Antialiasing);
    painter->setPen(Qt::NoPen);
    painter->setBrush(brush);
    painter->drawPath(roundedPath(rect, corners, frameRadius()));
}

//______________________________________________________________________________
bool Helper::isX11()
{
    static const bool s_isX11 = KWindowSystem::isPlatformX11();
    return s_isX11;
}

//______________________________________________________________________________
bool Helper::isWayland()
{
    static const bool s_isWayland = KWindowSystem::isPlatformWayland();
    return s_isWayland;
}

//______________________________________________________________________________
QRectF Helper::strokedRect(const QRectF &rect, const qreal penWidth) const
{
    /* With a pen stroke width of 1, the rectangle should have each of its
     * sides moved inwards by half a pixel. This allows the stroke to be
     * pixel perfect instead of blurry from sitting between pixels and
     * prevents the rectangle with a stroke from becoming larger than the
     * original size of the rectangle.
     */
    qreal adjustment = 0.5 * penWidth;
    return rect.adjusted(adjustment, adjustment, -adjustment, -adjustment);
}

//______________________________________________________________________________
QPainterPath Helper::roundedPath(const QRectF &rect, Corners corners, qreal radius) const
{
    QPainterPath path;

    // simple cases
    if (corners == 0) {
        path.addRect(rect);
        return path;
    }

    if (corners == AllCorners) {
        path.addRoundedRect(rect, radius, radius);
        return path;
    }

    const QSizeF cornerSize(2 * radius, 2 * radius);

    // rotate counterclockwise
    // top left corner
    if (corners & CornerTopLeft) {
        path.moveTo(rect.topLeft() + QPointF(radius, 0));
        path.arcTo(QRectF(rect.topLeft(), cornerSize), 90, 90);

    } else {
        path.moveTo(rect.topLeft());
    }

    // bottom left corner
    if (corners & CornerBottomLeft) {
        path.lineTo(rect.bottomLeft() - QPointF(0, radius));
        path.arcTo(QRectF(rect.bottomLeft() - QPointF(0, 2 * radius), cornerSize), 180, 90);

    } else {
        path.lineTo(rect.bottomLeft());
    }

    // bottom right corner
    if (corners & CornerBottomRight) {
        path.lineTo(rect.bottomRight() - QPointF(radius, 0));
        path.arcTo(QRectF(rect.bottomRight() - QPointF(2 * radius, 2 * radius), cornerSize), 270, 90);

    } else {
        path.lineTo(rect.bottomRight());
    }

    // top right corner
    if (corners & CornerTopRight) {
        path.lineTo(rect.topRight() + QPointF(0, radius));
        path.arcTo(QRectF(rect.topRight() - QPointF(2 * radius, 0), cornerSize), 0, 90);

    } else {
        path.lineTo(rect.topRight());
    }

    path.closeSubpath();
    return path;
}

//________________________________________________________________________________________________________
bool Helper::compositingActive() const
{
    if (isX11()) {
#if QT_VERSION < QT_VERSION_CHECK(6, 0, 0)
        return KWindowSystem::compositingActive();
#elif __has_include(<KX11Extras>)
        return KX11Extras::compositingActive();
#endif
    }

    return true;
}

//____________________________________________________________________
bool Helper::hasAlphaChannel(const QWidget *widget) const
{
    return compositingActive() && widget && widget->testAttribute(Qt::WA_TranslucentBackground);
}

//______________________________________________________________________________________
QPixmap Helper::coloredIcon(const QIcon &icon, const QPalette &palette, const QSize &size, qreal devicePixelRatio, QIcon::Mode mode, QIcon::State state)
{
    const QPalette activePalette = KIconLoader::global()->customPalette();
    const bool changePalette = activePalette != palette;
    if (changePalette) {
        KIconLoader::global()->setCustomPalette(palette);
    }
#if QT_VERSION >= QT_VERSION_CHECK(6, 0, 0)
    const QPixmap pixmap = icon.pixmap(size, devicePixelRatio, mode, state);
#else
    Q_UNUSED(devicePixelRatio);
    const QPixmap pixmap = icon.pixmap(size, mode, state);
#endif
    if (changePalette) {
        if (activePalette == QPalette()) {
            KIconLoader::global()->resetPalette();
        } else {
            KIconLoader::global()->setCustomPalette(activePalette);
        }
    }
    return pixmap;
}

bool Helper::shouldDrawToolsArea(const QWidget *widget) const
{
    if (!widget) {
        return false;
    }
    static bool isAuto = false;
    static QString borderSize;
    if (!_cachedAutoValid) {
        KConfigGroup kdecorationGroup(_kwinConfig->group(QStringLiteral("org.kde.kdecoration2")));
        isAuto = kdecorationGroup.readEntry("BorderSizeAuto", true);
        borderSize = kdecorationGroup.readEntry("BorderSize", "Normal");
        _cachedAutoValid = true;
    }
    if (isAuto) {
        auto window = widget->window();
        if (qobject_cast<const QDialog *>(widget)) {
            return true;
        }
        if (window) {
            auto handle = window->windowHandle();
            if (handle) {
                auto toolbar = qobject_cast<const QToolBar *>(widget);
                if (toolbar) {
                    if (toolbar->isFloating()) {
                        return false;
                    }
                }
                return true;
            }
        } else {
            return false;
        }
    }
    if (borderSize != "None" && borderSize != "NoSides") {
        return false;
    }
    return true;
}

Qt::Edges Helper::menuSeamlessEdges(const QWidget *widget)
{
    if (widget) {
        auto edges = widget->property(PropertyNames::menuSeamlessEdges).value<Qt::Edges>();
        // Fallback to older property
        if (edges == Qt::Edges() && widget->property(PropertyNames::isTopMenu).toBool()) {
            edges = Qt::TopEdge;
        }
        return edges;
    }
    return Qt::Edges();
}

}
